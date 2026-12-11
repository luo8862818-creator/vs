# -*- coding: utf-8 -*-
"""BCG 心率 / HRV gRPC 服务端。

启动
----
    python server.py                     # 默认 127.0.0.1:50051
    python server.py --addr 0.0.0.0:50051

接口见 protos/bcg_hrv.proto：
    AnalyzeSegment  整段分析：一段波形换一次完整指标（无状态）
    SetFs           设定 / 重置某 user_id 的采样率，并重建其实时分析器
    PushWave        按 user_id 推一段实时波形（采样率由 SetFs 设定）
    GetHrvResult    取该 user_id 最新的心率 / HRV 结果
    SetMetrics      按 user_id 上报心率 / 呼吸 / 状态（int）
    GetRespiration  读取该 user_id 最新一次的呼吸
    GetState        读取该 user_id 最新一次的状态
    PushRawData     推设备原始报文（hex，协议 V1.0.3 第 3.5.1 节）：解析出
                    BCG 心率波形(TYPE=0x01)/呼吸波形(TYPE=0x04)/设备端算法
                    结果(TYPE=0x06)，心率波形喂入实时分析器算心率 / HRV；
                    TYPE=0x06 的心率 / 呼吸 / 在位状态同时写入 SetMetrics 存储

每个 user_id 各持有一个 BCGRealtime 实例（内存态、进程内共享），互不干扰，
天然支持多设备并发接入。上报的心率/呼吸/状态同样按 user_id 各存一份、后写覆盖。
"""
import argparse
import os
import sys
import threading
from concurrent import futures

import numpy as np
import grpc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bcg_hrv_core          # noqa: E402  Cython 加密核心（.pyd）
import bcg_protocol          # noqa: E402  设备报文解析（协议 V1.0.3 第 3.5.1 节）
import bcg_hrv_pb2           # noqa: E402
import bcg_hrv_pb2_grpc      # noqa: E402

_MAX_MSG = 128 * 1024 * 1024     # 大段 1 kHz 波形可能远超默认 4 MB

_TIME_KEYS = ("hr_bpm", "mean_rr_ms", "sdnn_ms", "rmssd_ms", "pnn50_pct",
              "cvnn_pct", "valid_ratio", "detect_q")


# ---- 服务版本（构建期写入 bcg_hrv_core/_version.py，随核心一起编译加密）----
_SERVICE_VERSION = bcg_hrv_core.__version__
_SERVICE_BUILD_TIME = bcg_hrv_core.BUILD_TIME
_SERVICE_DESC = bcg_hrv_core.DESCRIPTION


def _reply(r, t_end, r5m=None, t5m=0.0):
    """核心库结果 dict -> HrvReply。数值字段仅在 ok == true 时有效。

    r5m 为 5 min 结算窗的最新结果（数据不足 300 s 时为 None，此时 hrv_5m 缺省，
    接收端用 HasField("hrv_5m") 判断）。
    """
    rep = bcg_hrv_pb2.HrvReply(
        ok=bool(r.get("ok", False)),
        message=str(r.get("message", "")),
        n_beats=int(r.get("n_beats", 0)),
        t_end=float(t_end),
    )
    for k in _TIME_KEYS:
        setattr(rep, k, float(r.get(k, 0.0)))
    freq = r.get("freq")
    if freq:
        for k in ("lf", "hf", "lf_hf", "lf_nu", "hf_nu"):
            setattr(rep.freq, k, float(freq.get(k, 0.0)))
    v = r.get("hr_est_bpm")
    rep.hr_est_valid = bool(r.get("hr_est_valid", False)) and v is not None
    if v is not None:
        rep.hr_est_bpm = float(v)
    rep.hr_est_gated = bool(r.get("hr_est_gated", False))
    if r5m is not None:
        rep.hrv_5m.CopyFrom(_reply(r5m, t5m))      # 嵌套层不再带 hrv_5m
    return rep


# ---- 用户上报的心率 / 呼吸 / 状态：按 user_id 各存一份（多用户互不干扰）----
# 线程池里多个 RPC 可能并发读写，用一把锁保护；后写覆盖先写。
_METRICS_LOCK = threading.Lock()
_METRICS = {}                       # user_id -> {"hr": int, "resp": int, "state": int}


def _write_metrics(user_id, hr, resp, state, sbp=None):
    """按 user_id 整体写入心率 / 呼吸 / 状态（后写覆盖先写）。

    sbp（收缩压，来自设备 0x06 算法结果包）为 None 时保留旧值 —— 该值只在
    PushRawData 收到有效收缩压时才更新，SetMetrics 不影响它。
    """
    with _METRICS_LOCK:
        rec = _METRICS.get(user_id) or {}
        rec.update({"hr": int(hr), "resp": int(resp), "state": int(state)})
        if sbp is not None:
            rec["sbp"] = int(sbp)
        _METRICS[user_id] = rec


def _get_metric(user_id, key, context):
    """读某 user_id 的一个字段，返回 IntReply；空 id 报参数错误、无记录 ok=False。"""
    uid = (user_id or "").strip()
    if not uid:
        context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
    with _METRICS_LOCK:
        rec = _METRICS.get(uid) or {}
    v = rec.get(key)
    if v is None:
        return bcg_hrv_pb2.IntReply(ok=False, message="该 user_id 无数据")
    return bcg_hrv_pb2.IntReply(ok=True, message="", value=int(v))


# ---- 每 user_id 的实时波形分析器（内存态，进程内共享）----
# 同一把锁既护字典也护 feed，避免同一 user_id 的并发推送互相踩踏；
# feed 是 CPU 密集（GIL 下本就串行），加锁不额外损失吞吐。
_WAVE_LOCK = threading.Lock()
_WAVE = {}      # user_id -> {"fs": float, "rt": BCGRealtime, "rt5m": BCGRealtime,
                #               "res": dict|None, "res5m": dict|None,
                #               "n": int, "t_end": float, "t_end5m": float}

# 5 min 结算窗（长窗 HRV，用于报告 / 归档）。与 65 s 实时窗并行运行：
# 每 60 s 重算一次 300 s 整段，CPU 开销约为主链路的 1/12 均摊。
# 实际值由下方全局参数表 _PARAMS 管理（可通过 SetParams 修改）。
_HRV5M_WIN_S = 300.0
_HRV5M_UPDATE_S = 60.0

# ---- 全局算法门控参数（A 类：纯策略，不含标定值）----
# 仅开放可直接改变“弃权 / 判定严格度 / 窗口周期”的参数；带通、吸附门控、
# 自适应带集等标定值一律保持编译期常量，避免误配造成灾难性偏差。
_PARAMS = {
    "motion_frac_thr": 0.10,       # 体动门控弃权阈值
    "consist_gate": "acf",         # 输出层门控策略：acf / jump / off
    "ok_mark_max_frac": 0.30,      # ok 判定：RR 标记比例上限
    "use_dense_span": True,        # 是否启用有效区裁剪
    "window_s": 65.0,              # 实时窗长（下次 SetFs 生效）
    "update_s": 5.0,               # 实时更新步长（下次 SetFs 生效）
    "window_5m_s": _HRV5M_WIN_S,   # 5 min 结算窗长（下次 SetFs 生效）
    "update_5m_s": _HRV5M_UPDATE_S,  # 5 min 结算步长（下次 SetFs 生效）
}
_GATE_MODES = ("acf", "jump", "off")


def _apply_live_params():
    """把「立即生效」类参数写入所有活跃分析器（不丢已缓存波形）。"""
    l4 = {k: _PARAMS[k] for k in ("motion_frac_thr", "consist_gate",
                                  "ok_mark_max_frac", "use_dense_span")}
    with _WAVE_LOCK:
        for st in _WAVE.values():
            for key in ("rt", "rt5m"):
                inst = st.get(key)
                if inst is None:
                    continue
                inst.use_dense_span = l4["use_dense_span"]
                inst.ok_max_frac = l4["ok_mark_max_frac"]
                inst.frac_thr = l4["motion_frac_thr"]
                inst.consist_gate = l4["consist_gate"]
                if inst._indep is not None:
                    inst._indep.frac_thr = l4["motion_frac_thr"]
                    inst._indep.consist_gate = l4["consist_gate"]


class BcgHrvServicer(bcg_hrv_pb2_grpc.BcgHrvServicer):
    def AnalyzeSegment(self, request, context):
        if request.fs <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "fs 必须为正")
        x = np.asarray(request.samples, dtype=np.float64)
        if not len(x):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "samples 为空")
        r = bcg_hrv_core.analyze_segment(
            x, request.fs, with_freq=request.with_freq,
            use_dense_span=_PARAMS["use_dense_span"],
            ok_max_frac=_PARAMS["ok_mark_max_frac"])
        return _reply(r, len(x) / request.fs)

    def SetFs(self, request, context):
        """设定 / 重置某 user_id 的采样率，并重建其实时分析器。"""
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        if request.fs <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "fs 必须为正")
        with _WAVE_LOCK:
            p = dict(_PARAMS)
            live = dict(use_dense_span=p["use_dense_span"],
                        ok_max_frac=p["ok_mark_max_frac"],
                        frac_thr=p["motion_frac_thr"],
                        consist_gate=p["consist_gate"])
            _WAVE[uid] = {"fs": float(request.fs),
                          "rt": bcg_hrv_core.BCGRealtime(
                              fs=request.fs, window_s=p["window_s"],
                              update_s=p["update_s"], **live),
                          # 5 min 结算窗：长窗、每 60 s 重算、不算独立心率口径
                          "rt5m": bcg_hrv_core.BCGRealtime(
                              fs=request.fs, window_s=p["window_5m_s"],
                              update_s=p["update_5m_s"],
                              min_s=p["window_5m_s"],
                              with_hr_est=False, **live),
                          "res": None, "res5m": None,
                          "n": 0, "t_end": 0.0, "t_end5m": 0.0}
        return bcg_hrv_pb2.SetReply(ok=True, message="已设置采样率")

    def PushWave(self, request, context):
        """推一段实时波形，累积到该 user_id 的分析器（采样率由 SetFs 设定）。"""
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        s = np.asarray(request.samples, dtype=np.float64).ravel()
        if not len(s):
            return bcg_hrv_pb2.SetReply(ok=False, message="samples 为空")
        with _WAVE_LOCK:
            sess = _WAVE.get(uid)
            if sess is None:
                return bcg_hrv_pb2.SetReply(
                    ok=False, message="请先调用 SetFs 设置采样率")
            sess["n"] += len(s)
            r = sess["rt"].feed(s)
            r5 = sess["rt5m"].feed(s)
            if r is not None:
                sess["res"] = r
                sess["t_end"] = sess["n"] / sess["fs"]
            if r5 is not None:
                sess["res5m"] = r5
                sess["t_end5m"] = sess["n"] / sess["fs"]
        return bcg_hrv_pb2.SetReply(ok=True, message="")

    def GetHrvResult(self, request, context):
        """取该 user_id 最新的心率 / HRV 结果（含 5 min 结算窗，若有）。"""
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        with _WAVE_LOCK:
            sess = _WAVE.get(uid)
            if sess is None:
                return bcg_hrv_pb2.HrvReply(
                    ok=False, message="该 user_id 无数据（未调用 SetFs）")
            res, t_end = sess["res"], sess["t_end"]
            res5, t5 = sess["res5m"], sess["t_end5m"]
        if res is None:
            return bcg_hrv_pb2.HrvReply(ok=False, message="尚无结果（数据不足）",
                                        t_end=float(t_end))
        return _reply(res, t_end, res5, t5)

    def SetMetrics(self, request, context):
        """上报心率 / 呼吸 / 状态（int），按 user_id 存最新一份。"""
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        _write_metrics(uid, request.hr, request.resp, request.state)
        return bcg_hrv_pb2.SetReply(ok=True, message="已写入")

    def GetRespiration(self, request, context):
        return _get_metric(request.user_id, "resp", context)

    def GetState(self, request, context):
        return _get_metric(request.user_id, "state", context)

    def GetHypertension(self, request, context):
        """读取该 user_id 最新收缩压 SBP（mmHg）；从未收到有效值时 ok=false。"""
        return _get_metric(request.user_id, "sbp", context)

    def PushRawData(self, request, context):
        """推设备原始报文（hex，协议 V1.0.3 第 3.5.1 节，可含多个拼接包）。

        解析出心率波形(TYPE=0x01) / 呼吸波形(TYPE=0x04) / 设备端算法结果
        (TYPE=0x06) 等；心率波形喂入该 user_id 的实时分析器（采样率由
        SetFs 设定，设备默认 64 Hz），回包带逐包解析结果与最新心率 / HRV。
        TYPE=0x06 的心率 / 呼吸 / 在位状态同时写入 SetMetrics 存储，
        收缩压（有效时）一并存入，可分别由 GetRespiration / GetState /
        GetHypertension 读取。
        """
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        try:
            pkts = bcg_protocol.parse_hex(request.data)
        except bcg_protocol.ProtocolError as e:
            return bcg_hrv_pb2.RawDataReply(ok=False,
                                            message="报文解析失败：%s" % e)
        if not pkts:
            return bcg_hrv_pb2.RawDataReply(ok=False, message="未解析到任何数据包")

        rep = bcg_hrv_pb2.RawDataReply(ok=True, n_packets=len(pkts))
        wave = []                                   # TYPE=0x01 心率波形合计
        last_algo = None                            # 最后一个 TYPE=0x06 算法结果
        for p in pkts:
            pp = rep.packets.add()
            pp.type = int(p["type"])
            pp.seq = -1 if p["seq"] is None else int(p["seq"])
            w = p.get("wave")
            if w:
                pp.wave.extend(w)
                if p["type"] == 0x01:               # 仅心率波形喂算法
                    wave.extend(w)
            algo = p.get("algo")
            if algo is not None:                    # TYPE=0x06 设备端算法结果
                last_algo = algo
                pp.has_algo = True
                pp.bed_state = int(algo.get("bed_state", 0))
                pp.signal_quality = int(algo.get("signal_quality", 0))
                pp.dev_hr = int(algo.get("hr", 0))
                pp.dev_resp = int(algo.get("resp", 0))
        rep.wave_points = len(wave)

        # 设备端算法结果中的心率 / 呼吸 / 在位状态，视同 SetMetrics 上报一份，
        # 供 GetRespiration / GetState 读取（多次调用后写覆盖先写）；
        # 收缩压（bp_systolic，255 = 未计算出）有效时一并存入，供 GetHypertension 读取
        if last_algo is not None:
            sbp = last_algo.get("bp_systolic")
            _write_metrics(uid,
                           last_algo.get("hr", 0),
                           last_algo.get("resp", 0),
                           last_algo.get("bed_state", 0),
                           sbp=None if sbp in (None, 255) else sbp)

        # 心率波形喂入实时分析器（与 PushWave 同一会话，采样率由 SetFs 设定）
        with _WAVE_LOCK:
            sess = _WAVE.get(uid)
            if sess is None:
                if wave:
                    rep.ok = False
                    rep.message = ("心率波形未喂入：请先调用 SetFs 设置采样率"
                                   "（设备默认 64 Hz）")
                rep.hrv.CopyFrom(bcg_hrv_pb2.HrvReply(
                    ok=False, message="该 user_id 无数据（未调用 SetFs）"))
                return rep
            if wave:
                s = np.asarray(wave, dtype=np.float64)
                sess["n"] += len(s)
                r = sess["rt"].feed(s)
                r5 = sess["rt5m"].feed(s)
                if r is not None:
                    sess["res"] = r
                    sess["t_end"] = sess["n"] / sess["fs"]
                if r5 is not None:
                    sess["res5m"] = r5
                    sess["t_end5m"] = sess["n"] / sess["fs"]
            res, t_end = sess["res"], sess["t_end"]
            res5, t5 = sess["res5m"], sess["t_end5m"]
        if res is None:
            rep.hrv.CopyFrom(bcg_hrv_pb2.HrvReply(
                ok=False, message="尚无结果（数据不足）", t_end=float(t_end)))
        else:
            rep.hrv.CopyFrom(_reply(res, t_end, res5, t5))
        return rep

    def GetVersion(self, request, context):
        """查询服务版本号（算法核心 + 接口协议）。"""
        return bcg_hrv_pb2.VersionReply(
            version=_SERVICE_VERSION,
            build_time=_SERVICE_BUILD_TIME,
            description=_SERVICE_DESC,
        )

    def SetParams(self, request, context):
        """设定全局算法门控参数；未赋值的 optional 字段不修改。"""
        upd = {}
        if request.HasField("motion_frac_thr"):
            v = float(request.motion_frac_thr)
            if not (0.0 < v <= 1.0):
                context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                              "motion_frac_thr 必须 ∈ (0, 1]")
            upd["motion_frac_thr"] = v
        if request.HasField("consist_gate"):
            v = (request.consist_gate or "").strip().lower()
            if v not in _GATE_MODES:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                              "consist_gate 必须是 %s 之一" % "/".join(_GATE_MODES))
            upd["consist_gate"] = v
        if request.HasField("ok_mark_max_frac"):
            v = float(request.ok_mark_max_frac)
            if not (0.0 < v <= 1.0):
                context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                              "ok_mark_max_frac 必须 ∈ (0, 1]")
            upd["ok_mark_max_frac"] = v
        if request.HasField("use_dense_span"):
            upd["use_dense_span"] = bool(request.use_dense_span)

        # 窗口周期类：只影响此后 SetFs 新建的分析器
        for name in ("window_s", "update_s", "window_5m_s", "update_5m_s"):
            if request.HasField(name):
                v = float(getattr(request, name))
                if v <= 0:
                    context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                  "%s 必须为正" % name)
                upd[name] = v
        if ("window_s" in upd and upd["window_s"] < 20.0):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                          "window_s 不得小于 20 s")
        if "update_s" in upd and "window_s" in upd:
            if upd["update_s"] > upd["window_s"]:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                              "update_s 不得大于 window_s")
        if "window_5m_s" in upd and "update_5m_s" in upd:
            if upd["update_5m_s"] > upd["window_5m_s"]:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                              "update_5m_s 不得大于 window_5m_s")

        if upd:
            _PARAMS.update(upd)
            _apply_live_params()
        return bcg_hrv_pb2.SetReply(
            ok=True,
            message=("已更新 %d 项参数（%s）；窗口周期类将在下次 SetFs 生效"
                     % (len(upd), ", ".join(sorted(upd))) if upd
                     else "未传任何字段，参数未变"))

    def GetParams(self, request, context):
        """查询当前全局算法门控参数。"""
        return bcg_hrv_pb2.ParamsReply(
            ok=True, message="当前生效值",
            motion_frac_thr=_PARAMS["motion_frac_thr"],
            consist_gate=_PARAMS["consist_gate"],
            ok_mark_max_frac=_PARAMS["ok_mark_max_frac"],
            use_dense_span=_PARAMS["use_dense_span"],
            window_s=_PARAMS["window_s"],
            update_s=_PARAMS["update_s"],
            window_5m_s=_PARAMS["window_5m_s"],
            update_5m_s=_PARAMS["update_5m_s"],
        )


def serve(addr, workers):
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=workers),
        options=[
            ("grpc.max_receive_message_length", _MAX_MSG),
            ("grpc.max_send_message_length", _MAX_MSG),
        ],
    )
    bcg_hrv_pb2_grpc.add_BcgHrvServicer_to_server(BcgHrvServicer(), server)
    server.add_insecure_port(addr)
    server.start()
    print("BCG HRV gRPC 服务已启动: %s（线程池 %d）" % (addr, workers))
    server.wait_for_termination()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--addr", default="127.0.0.1:50051")
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()
    print("BCG HRV gRPC 服务 %s | 构建时间 %s" % (_SERVICE_VERSION, _SERVICE_BUILD_TIME))
    serve(args.addr, args.workers)
