# -*- coding: utf-8 -*-
"""BCG 数据模型层（对标 core/model/sleep_info.py）。

把 gRPC 返回的 protobuf 消息包成友好 Python 对象：
- HrvData        包装 HrvReply（心率/HRV 指标，含嵌套 hrv_5m 5 分钟结算窗）
- RawPacketData  包装 ParsedPacket（逐包解析结果）
- RawDataData    包装 RawDataReply（报文解析 + 喂入后的 hrv）
- IntReplyData   包装 IntReply（GetRespiration / GetState / GetHypertension 统一返回）
- VersionData    包装 VersionReply（GetVersion）
- ParamsData     包装 ParamsReply（GetParams / SetParams 生效值）

模型只做字段透传与可读 repr，不调 RPC、不做业务校验。
"""
from __future__ import annotations

from typing import List, Optional


class HrvData:
    """HrvReply 友好封装。嵌套 hrv_5m（5 分钟结算窗）以平铺字段暴露。"""

    def __init__(self, reply):
        self.ok = bool(reply.ok)
        self.message = str(reply.message)
        self.hr_bpm = float(reply.hr_bpm)
        self.mean_rr_ms = float(reply.mean_rr_ms)
        self.sdnn_ms = float(reply.sdnn_ms)
        self.rmssd_ms = float(reply.rmssd_ms)
        self.pnn50_pct = float(reply.pnn50_pct)
        self.cvnn_pct = float(reply.cvnn_pct)
        self.n_beats = int(reply.n_beats)
        self.valid_ratio = float(reply.valid_ratio)
        self.detect_q = float(reply.detect_q)
        self.t_end = float(reply.t_end)
        self.hr_est_bpm = float(reply.hr_est_bpm)
        self.hr_est_valid = bool(reply.hr_est_valid)
        self.hr_est_gated = bool(reply.hr_est_gated)
        # 5 分钟结算窗（嵌套 HrvReply，HasField 判断存在性）
        self.has_5m = reply.HasField("hrv_5m")
        if self.has_5m:
            m = reply.hrv_5m
            self.h5m_ok = bool(m.ok)
            self.h5m_hr_bpm = float(m.hr_bpm)
            self.h5m_sdnn_ms = float(m.sdnn_ms)
            self.h5m_rmssd_ms = float(m.rmssd_ms)
            self.h5m_pnn50_pct = float(m.pnn50_pct)
            self.h5m_n_beats = int(m.n_beats)
            self.h5m_hr_est_valid = bool(m.hr_est_valid)
            self.h5m_hr_est_bpm = float(m.hr_est_bpm)
        else:
            self.h5m_ok = False
            self.h5m_hr_bpm = 0.0
            self.h5m_sdnn_ms = 0.0
            self.h5m_rmssd_ms = 0.0
            self.h5m_pnn50_pct = 0.0
            self.h5m_n_beats = 0
            self.h5m_hr_est_valid = False
            self.h5m_hr_est_bpm = 0.0

    def __repr__(self) -> str:
        return ("HrvData(ok=%s hr_bpm=%.1f sdnn=%.1f rmssd=%.1f n_beats=%d "
                "t_end=%.1f hr_est_valid=%s has_5m=%s msg=%r)"
                % (self.ok, self.hr_bpm, self.sdnn_ms, self.rmssd_ms,
                   self.n_beats, self.t_end, self.hr_est_valid,
                   self.has_5m, self.message))


class RawPacketData:
    """ParsedPacket 友好封装。"""

    def __init__(self, pkt):
        self.type = int(pkt.type)
        self.seq = int(pkt.seq)
        self.wave: List[float] = [float(x) for x in pkt.wave]
        self.has_algo = bool(pkt.has_algo)
        self.bed_state = int(pkt.bed_state)
        self.signal_quality = int(pkt.signal_quality)
        self.dev_hr = int(pkt.dev_hr)
        self.dev_resp = int(pkt.dev_resp)

    def __repr__(self) -> str:
        return ("RawPacketData(type=0x%02X seq=%d wave_pts=%d has_algo=%s "
                "dev_hr=%d dev_resp=%d)"
                % (self.type, self.seq, len(self.wave), self.has_algo,
                   self.dev_hr, self.dev_resp))


class RawDataData:
    """RawDataReply 友好封装。"""

    def __init__(self, reply):
        self.ok = bool(reply.ok)
        self.message = str(reply.message)
        self.n_packets = int(reply.n_packets)
        self.packets: List[RawPacketData] = [RawPacketData(p) for p in reply.packets]
        self.wave_points = int(reply.wave_points)
        self.hrv: Optional[HrvData] = HrvData(reply.hrv) if reply.HasField("hrv") else None

    def __repr__(self) -> str:
        return ("RawDataData(ok=%s n_packets=%d wave_points=%d hrv_ok=%s msg=%r)"
                % (self.ok, self.n_packets, self.wave_points,
                   self.hrv.ok if self.hrv else None, self.message))


class IntReplyData:
    """IntReply 友好封装（GetRespiration / GetState / GetHypertension 共用）。"""

    def __init__(self, reply):
        self.ok = bool(reply.ok)
        self.message = str(reply.message)
        self.value = int(reply.value)

    def __repr__(self) -> str:
        return "IntReplyData(ok=%s value=%d msg=%r)" % (self.ok, self.value, self.message)


class VersionData:
    """VersionReply 友好封装（V1.0.1 GetVersion）。"""

    def __init__(self, reply):
        self.version = str(reply.version)
        self.build_time = str(reply.build_time)
        self.description = str(reply.description)

    def __repr__(self) -> str:
        return "VersionData(version=%r build_time=%r desc=%r)" % (
            self.version, self.build_time, self.description)


class ParamsData:
    """ParamsReply 友好封装（V1.0.1 GetParams）。"""

    def __init__(self, reply):
        self.ok = bool(reply.ok)
        self.message = str(reply.message)
        self.motion_frac_thr = float(reply.motion_frac_thr)
        self.consist_gate = str(reply.consist_gate)
        self.ok_mark_max_frac = float(reply.ok_mark_max_frac)
        self.use_dense_span = bool(reply.use_dense_span)
        self.window_s = float(reply.window_s)
        self.update_s = float(reply.update_s)
        self.window_5m_s = float(reply.window_5m_s)
        self.update_5m_s = float(reply.update_5m_s)

    def as_dict(self) -> dict:
        return {
            "motion_frac_thr": self.motion_frac_thr,
            "consist_gate": self.consist_gate,
            "ok_mark_max_frac": self.ok_mark_max_frac,
            "use_dense_span": self.use_dense_span,
            "window_s": self.window_s,
            "update_s": self.update_s,
            "window_5m_s": self.window_5m_s,
            "update_5m_s": self.update_5m_s,
        }

    def __repr__(self) -> str:
        return ("ParamsData(motion_thr=%.2f gate=%s ok_mark=%.2f dense=%s "
                "win=%.0f/%.0f 5m=%.0f/%.0f)"
                % (self.motion_frac_thr, self.consist_gate,
                   self.ok_mark_max_frac, self.use_dense_span,
                   self.window_s, self.update_s,
                   self.window_5m_s, self.update_5m_s))
