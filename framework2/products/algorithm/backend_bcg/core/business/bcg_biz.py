# -*- coding: utf-8 -*-
"""BCG 业务编排层（对标 core/business/sleep_biz.py）。

把"SetFs → 循环 PushRawData → GetHrvResult"这一典型实时流程固化成单入口方法，
对外只暴露业务动作，内部完成 gRPC 调用与 model 封装。

同时包含 client_demo.py 的三条 HRV 业务通路（研发给的示例代码）：
  1. run_segment          整段 AnalyzeSegment（离线，无状态）
  2. run_push_wave        SetFs + PushWave + GetHrvResult（裸波形实时，分块推送）
  3. run_push_raw_data    SetFs + PushRawData（原始报文实时，设备 hex 格式）

数据文件加载工具见 core/utils/bcg_util.py。
"""
from __future__ import annotations

from typing import List, Optional, Tuple

import grpc
import numpy as np

from core.api.bcg_grpc_api import BcgGrpcApi
from core.model.bcg_model import (
    HrvData, RawDataData, IntReplyData, VersionData, ParamsData,
)
from core.utils.bcg_util import (
    DEVICE_BCG_FS_DEFAULT, SAMPLE_HR_WAVE,
)
from core.utils.logger import Logger


class BcgBusiness(Logger):
    """BCG 实时分析业务：采样率设置 / 报文推送 / 结果获取 / 多用户隔离。"""

    def __init__(self, api: BcgGrpcApi, fs: float = 64.0):
        super().__init__(log_file="logs/bcg_biz.log", log_mode="simple")
        self.api = api
        self.fs = fs

    # ---- 单入口：设置采样率 ----
    def set_fs(self, user_id: str, fs: float = None) -> bool:
        fs = fs or self.fs
        rep = self.api.set_fs(user_id, fs)
        self.log_info("SetFs(%s, %.1f) -> ok=%s %s" % (user_id, fs, rep.ok, rep.message))
        return rep.ok

    # ---- 单入口：推一帧原始报文，返回解析模型 ----
    def push_raw(self, user_id: str, data: str) -> RawDataData:
        rep = self.api.push_raw_data(user_id, data)
        model = RawDataData(rep)
        self.log_info("PushRaw(%s) -> %s" % (user_id, model))
        return model

    # ---- 单入口：取最新 HRV 结果 ----
    def get_hrv(self, user_id: str) -> HrvData:
        rep = self.api.get_hrv_result(user_id)
        model = HrvData(rep)
        self.log_info("GetHrv(%s) -> %s" % (user_id, model))
        return model

    # ---- V1.0.1：版本查询 ----
    def get_version(self) -> VersionData:
        rep = self.api.get_version()
        model = VersionData(rep)
        self.log_info("GetVersion -> %s" % model)
        return model

    # ---- V1.0.1：上报 / 读取心率·呼吸·状态 ----
    def set_metrics(self, user_id: str, hr: int, resp: int, state: int) -> bool:
        rep = self.api.set_metrics(user_id, hr, resp, state)
        self.log_info("SetMetrics(%s, hr=%d resp=%d state=%d) -> ok=%s"
                      % (user_id, hr, resp, state, rep.ok))
        return rep.ok

    def get_respiration(self, user_id: str) -> IntReplyData:
        rep = self.api.get_respiration(user_id)
        model = IntReplyData(rep)
        self.log_info("GetRespiration(%s) -> %s" % (user_id, model))
        return model

    def get_state(self, user_id: str) -> IntReplyData:
        rep = self.api.get_state(user_id)
        model = IntReplyData(rep)
        self.log_info("GetState(%s) -> %s" % (user_id, model))
        return model

    # ---- V1.0.1：读收缩压（0x06 包里透传的 SBP） ----
    def get_hypertension(self, user_id: str) -> IntReplyData:
        rep = self.api.get_hypertension(user_id)
        model = IntReplyData(rep)
        self.log_info("GetHypertension(%s) -> %s" % (user_id, model))
        return model

    # ---- V1.0.1：全局算法门控参数 ----
    def set_params(self, **kwargs):
        rep = self.api.set_params(**kwargs)
        self.log_info("SetParams(%s) -> ok=%s %s" % (kwargs, rep.ok, rep.message))
        return rep  # 返回原始 SetReply（含 message），便于 YAML 断言"下次 SetFs"提示

    def get_params(self) -> ParamsData:
        rep = self.api.get_params()
        model = ParamsData(rep)
        self.log_info("GetParams -> %s" % model)
        return model

    # ---- 单入口：循环喂心率报文直到累积 target_seconds 秒，收集 t_end 更新点 ----
    def feed_hr_wave(self, user_id: str, target_seconds: float = 25.0,
                     sample_points: int = 25, fs: float = None) -> List[float]:
        """用内置心率包循环重放，累积约 target_seconds 秒，返回 t_end 更新序列。

        每包 sample_points 点 @fs Hz ≈ sample_points/fs 秒；循环直到累计秒数达标。
        """
        fs = fs or self.fs
        per_pkt = sample_points / fs
        n_packets = int(target_seconds / per_pkt) + 1
        t_seq: List[float] = []
        for _ in range(n_packets):
            rep = self.api.push_raw_data(user_id, SAMPLE_HR_WAVE)
            # 静态样例包循环重放下算法可能因 RR 标记率超限返回 ok=false，
            # 但结果字段(t_end/n_beats)仍会推进；这里按 t_end>0 收集更新点，
            # 以验证"出值节奏/单调递增/预热期"等接口行为。
            if rep.ok and rep.HasField("hrv") and rep.hrv.t_end > 0:
                t = float(rep.hrv.t_end)
                if not t_seq or abs(t - t_seq[-1]) > 1e-6:
                    t_seq.append(t)
        self.log_info("feed_hr_wave(%s, target=%.0fs) 喂 %d 包，更新点 %d 个"
                      % (user_id, target_seconds, n_packets, len(t_seq)))
        return t_seq

    # ---- 工具：期望 gRPC INVALID_ARGUMENT ----
    @staticmethod
    def expect_invalid_arg(fn, what: str):
        try:
            fn()
        except grpc.RpcError as e:
            assert e.code() == grpc.StatusCode.INVALID_ARGUMENT, \
                "%s：期望 INVALID_ARGUMENT，实际 %s" % (what, e.code().name)
            return
        raise AssertionError("%s：期望抛 INVALID_ARGUMENT，实际正常返回" % what)

    # ==========================================================================
    # 以下三条 HRV 业务通路移植自 client_demo.py（研发给的示例代码）
    # ==========================================================================

    # ---- 通路 1：整段 AnalyzeSegment（离线，无状态） ----
    def run_segment(self, samples: np.ndarray, fs: float, with_freq: bool = True) -> HrvData:
        """整段波形离线分析：一次 AnalyzeSegment 调用返回完整 HRV 结果。

        适合无会话态的一次性评估，不走 SetFs / PushWave 累积。
        samples 可以是单列 numpy 数组（loadtxt / 实测波形 / PPG 等）。
        """
        x = np.asarray(samples, dtype=np.float64).ravel()
        self.log_info("run_segment: %d 点 @ %.2f Hz（时长 %.1f s）"
                      % (len(x), fs, len(x) / fs))
        rep = self.api.analyze_segment(x.tolist(), fs, with_freq=with_freq)
        model = HrvData(rep)
        self.log_info("run_segment -> %s" % model)
        return model

    # ---- 通路 2：SetFs + PushWave + GetHrvResult（裸波形实时，分块推送） ----
    def run_push_wave(self, samples: np.ndarray, fs: float, user_id: str,
                      chunk_s: float = 2.0) -> Tuple[HrvData, List[HrvData]]:
        """裸波形实时通路：先 SetFs，然后每 chunk_s 秒一块 PushWave，每块后 GetHrvResult。

        返回 (最终 HrvData, 所有中间 HrvData)；t_end 单调递增、最终拍数足够即视为通路正常。
        """
        x = np.asarray(samples, dtype=np.float64).ravel()
        self.log_info("run_push_wave: %d 点 @ %.2f Hz，分块 %.1f s，user_id=%s"
                      % (len(x), fs, chunk_s, user_id))
        self.set_fs(user_id, fs)
        n = max(1, int(chunk_s * fs))
        all_results: List[HrvData] = []
        for i in range(0, len(x), n):
            self.api.push_wave(user_id, x[i:i + n].tolist())
            rep = self.api.get_hrv_result(user_id)
            hrv = HrvData(rep)
            if hrv.t_end > 0 and (not all_results or abs(hrv.t_end - all_results[-1].t_end) > 1e-6):
                all_results.append(hrv)
        final = all_results[-1] if all_results else self.get_hrv(user_id)
        self.log_info("run_push_wave -> 分块 %d 次，更新点 %d，最终 %s"
                      % ((len(x) + n - 1) // n, len(all_results), final))
        return final, all_results

    # ---- 通路 3：SetFs + PushRawData（原始报文实时，设备 hex 格式） ----
    def run_push_raw_data(self, hexes: List[str], user_id: str,
                          fs: float = DEVICE_BCG_FS_DEFAULT,
                          loops: int = 1) -> Tuple[HrvData, List[Tuple[int, HrvData]]]:
        """原始报文实时通路（client_demo.py 推荐通路）：SetFs → 每条 hex 一次 PushRawData。

        datas/*/*床垫/枕头-ecg.txt 每行一条设备 hex 报文，直接喂入即可。
        loops=1 只推一次（短时日志可能看不到滑窗更新）；≥2 循环重放凑够 65 s 实时窗。

        返回 (最终 HrvData, [(loop, HrvData), ...] 所有带 hr_est 更新的中间结果)。
        同时可以用 BcgBusiness.get_respiration(user_id) / get_state(user_id) 读回 SetMetrics。
        """
        if not hexes:
            self.log_warning("run_push_raw_data: hexes 为空，直接返回空结果")
            # 手工构造最小 HrvData（不走 protobuf reply 解析），HasField 用 lambda 兜底
            empty_obj = type("EmptyReply", (), {
                "ok": False, "message": "无输入", "t_end": 0.0,
                "hr_bpm": 0, "sdnn_ms": 0, "rmssd_ms": 0, "n_beats": 0,
                "mean_rr_ms": 0, "pnn50_pct": 0, "cvnn_pct": 0,
                "valid_ratio": 0, "detect_q": 0,
                "hr_est_bpm": 0, "hr_est_valid": False, "hr_est_gated": False,
                "HasField": lambda self, f: False,
            })()
            return HrvData(empty_obj), []

        self.log_info("run_push_raw_data: %d 条 hex × %d 轮 @ %.1f Hz，user_id=%s"
                      % (len(hexes), loops, fs, user_id))
        self.set_fs(user_id, fs)

        updates: List[Tuple[int, HrvData]] = []
        last_t = -1.0
        total_wave = 0
        for loop in range(1, loops + 1):
            for idx, hex_str in enumerate(hexes):
                rep = self.api.push_raw_data(user_id, hex_str)
                total_wave += rep.wave_points
                if rep.ok and rep.HasField("hrv") and rep.hrv.t_end > 0.0 \
                        and rep.hrv.t_end != last_t:
                    last_t = rep.hrv.t_end
                    hrv = HrvData(rep.hrv)
                    updates.append((loop, hrv))

        final = updates[-1][1] if updates else self.get_hrv(user_id)
        self.log_info("run_push_raw_data -> 喂入心率波形合计 %d 点（%.1f s @ %.1f Hz），"
                      "更新点 %d 个，最终 %s"
                      % (total_wave, total_wave / fs, fs, len(updates), final))
        return final, updates

    # ---- 辅助：格式化 HrvData 输出（对标 client_demo.py fmt 函数） ----
    @staticmethod
    def fmt_hrv(hrv: HrvData) -> str:
        """把 HrvData 格式化成一行可读 HRV 摘要，供日志打印 / pytest -v 输出。"""
        if hrv.hr_est_valid:
            hr_s = "HR %5.1f bpm%s" % (hrv.hr_est_bpm,
                                       "（体动，保持值）" if hrv.hr_est_gated else "")
            if hrv.ok:
                hr_s += " | RR口径 %5.1f bpm" % hrv.hr_bpm
        elif hrv.ok:
            hr_s = "HR %5.1f bpm（RR口径，独立口径预热中）" % hrv.hr_bpm
        else:
            hr_s = "HR --（独立口径预热中）"
        if not hrv.ok:
            return hr_s + " | RR链不可信：%s（拍 %d）" % (hrv.message, hrv.n_beats)
        return ("%s | SDNN %6.2f ms | RMSSD %6.2f ms | pNN50 %5.1f%% | "
                "拍 %3d | 干净 %3.0f%% | t_end %6.1fs"
                % (hr_s, hrv.sdnn_ms, hrv.rmssd_ms, hrv.pnn50_pct,
                   hrv.n_beats, 100.0 * hrv.valid_ratio, hrv.t_end))
