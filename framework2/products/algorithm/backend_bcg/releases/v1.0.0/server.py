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


# ---- 服务版本（与 build.py 中的 --version 保持一致）----
_SERVICE_VERSION = "V1.0.0"
_SERVICE_BUILD_TIME = "2026-10-23T00:00:00"
_SERVICE_DESC = "BCG HRV 算法服务 v1.0.0，含双窗 HRV（65s 实时 + 5min 结算）"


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


def _write_metrics(user_id, hr, resp, state):
    """按 user_id 整体写入心率 / 呼吸 / 状态（后写覆盖先写）。"""
    with _METRICS_LOCK:
        _METRICS[user_id] = {"hr": int(hr), "resp": int(resp), "state": int(state)}


def _get_metric(user_id, key, context):
    """读某 user_id 的一个字段，返回 IntReply；空 id 报参数错误、无记录 ok=False。"""
    uid = (user_id or "").strip()
    if not uid:
        context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
    with _METRICS_LOCK:
        rec = _METRICS.get(uid)
    if rec is None:
        return bcg_hrv_pb2.IntReply(ok=False, message="该 user_id 无数据")
    return bcg_hrv_pb2.IntReply(ok=True, message="", value=int(rec[key]))


# ---- 每 user_id 的实时波形分析器（内存态，进程内共享）----
# 同一把锁既护字典也护 feed，避免同一 user_id 的并发推送互相踩踏；
# feed 是 CPU 密集（GIL 下本就串行），加锁不额外损失吞吐。
_WAVE_LOCK = threading.Lock()
_WAVE = {}      # user_id -> {"fs": float, "rt": BCGRealtime, "rt5m": BCGRealtime,
                #               "res": dict|None, "res5m": dict|None,
                #               "n": int, "t_end": float, "t_end5m": float}

# 5 min 结算窗（长窗 HRV，用于报告 / 归档）。与 65 s 实时窗并行运行：
# 每 60 s 重算一次 300 s 整段，CPU 开销约为主链路的 1/12 均摊。
_HRV5M_WIN_S = 300.0
_HRV5M_UPDATE_S = 60.0


class BcgHrvServicer(bcg_hrv_pb2_grpc.BcgHrvServicer):
    def AnalyzeSegment(self, request, context):
        if request.fs <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "fs 必须为正")
        x = np.asarray(request.samples, dtype=np.float64)
        if not len(x):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "samples 为空")
        r = bcg_hrv_core.analyze_segment(x, request.fs,
                                         with_freq=request.with_freq)
        return _reply(r, len(x) / request.fs)

    def SetFs(self, request, context):
        """设定 / 重置某 user_id 的采样率，并重建其实时分析器。"""
        uid = (request.user_id or "").strip()
        if not uid:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "user_id 不能为空")
        if request.fs <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "fs 必须为正")
        with _WAVE_LOCK:
            _WAVE[uid] = {"fs": float(request.fs),
                          "rt": bcg_hrv_core.BCGRealtime(fs=request.fs),
                          # 5 min 结算窗：长窗、每 60 s 重算、不算独立心率口径
                          "rt5m": bcg_hrv_core.BCGRealtime(
                              fs=request.fs, window_s=_HRV5M_WIN_S,
                              update_s=_HRV5M_UPDATE_S, min_s=_HRV5M_WIN_S,
                              with_hr_est=False),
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

    def PushRawData(self, request, context):
        """推设备原始报文（hex，协议 V1.0.3 第 3.5.1 节，可含多个拼接包）。

        解析出心率波形(TYPE=0x01) / 呼吸波形(TYPE=0x04) / 设备端算法结果
        (TYPE=0x06) 等；心率波形喂入该 user_id 的实时分析器（采样率由
        SetFs 设定，设备默认 64 Hz），回包带逐包解析结果与最新心率 / HRV。
        TYPE=0x06 的心率 / 呼吸 / 在位状态同时写入 SetMetrics 存储，
        可直接由 GetRespiration / GetState 读取。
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
        # 供 GetRespiration / GetState 读取（多次调用后写覆盖先写）
        if last_algo is not None:
            _write_metrics(uid,
                           last_algo.get("hr", 0),
                           last_algo.get("resp", 0),
                           last_algo.get("bed_state", 0))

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
