# -*- coding: utf-8 -*-
"""BCG 领域断言、样例数据、真实数据文件加载工具。

提供：
- SAMPLE_PACKETS       协议 V1.0.3 第 3.5.1 节内置样例报文（取自提测单）
- BcgAssert            领域断言方法（每条断言自带日志，失败抛 AssertionError）
- load_ecg_file        解析 datas/*/*床垫/枕头-ecg.txt（timestamp + hex 每行）
- load_hex_lines       解析 hex 报文日志（支持两种格式：data=xxx 或 timestamp hex -1 -1）
- load_vitals_file     解析血氧仪 vitals.txt（CMS50E HR + SpO2 参考真值）
"""
from __future__ import annotations

import os
import re
from typing import List, Optional, Tuple

from core.utils.logger import Logger

# ---------- 内置样例报文（协议 V1.0.3 第 3.5.1 节） ----------
SAMPLE_HR_WAVE = (
    "01333d257f23151f641d6a1dcf1e851efe20da221d21691ee21e36"
    "1d681e211fd221ec21ed225f21671f4d1d051cee1f011f1c1d53"
)
SAMPLE_RESP_WAVE = (
    "04330920f220621fd11f3e1ea81e101d751cd71c341b8c1adf1a2c"
    "197418b517ef17241652157a149c13b912d111e510f610040f10"
)
SAMPLE_ALGO = "0614020c4d140000550027ff00020001011b73450201"
SAMPLE_UNKNOWN = "7f0100"
#: V1.0.1：0x02 加速度包（type=0x02, len=0x49=73, seq=0x9b=155, wave 为空）
SAMPLE_ACCEL = (
    "02499bfd8e0209fdf1fd8e0203fdeafd8a01fdfdeafd8401f7fde6fd"
    "8601f9fde8fd8a0205fde6fd8c020bfde8fd92020dfdecfd900205fdee"
    "fd8801f3fdeefd8401f3fdeefd8801f7fdf3"
)

# 0x01 心率包期望值
HR_EXPECT = {"type": 0x01, "seq": 61, "n_points": 25, "first_point": 9599.0}
# 0x06 算法包期望值
ALGO_EXPECT = {"bed_state": 2, "signal_quality": 12, "dev_hr": 77, "dev_resp": 20}

#: V1.0.1 全局算法门控参数出厂默认值（对齐 server.py _PARAMS）
PARAM_DEFAULTS = {
    "motion_frac_thr": 0.10,
    "consist_gate": "acf",
    "ok_mark_max_frac": 0.30,
    "use_dense_span": True,
    "window_s": 65.0,
    "update_s": 5.0,
    "window_5m_s": 300.0,
    "update_5m_s": 60.0,
}


def algo_hex(hr: int = 75, resp: int = 15, sbp: int = 120, dbp: int = 80,
             bed_state: int = 2, quality: int = 60) -> str:
    """按协议 3.5.1.7 拼一个 20 字节 TYPE=0x06 算法结果包（含收缩压）。

    sbp=255 表示设备未计算出血压，服务端不会覆盖已有有效值（V1.0.1 GetHypertension 用）。
    """
    a = [bed_state, quality, int(hr), int(resp), 3, 1, 0, 0,
         50, 50, 2, 2, 1, 10, 10, 25, int(dbp), int(sbp), 0, 1]
    return "06%02x" % len(a) + "".join("%02x" % v for v in a)


class BcgAssert(Logger):
    """BCG 领域断言：每条断言通过记日志，失败抛 AssertionError。"""

    def __init__(self):
        super().__init__(log_file="logs/bcg_assert.log", log_level="DEBUG",
                         log_mode="simple")

    # ---- 报文解析断言 ----
    def assert_hr_wave_packet(self, pkt):
        assert pkt.type == HR_EXPECT["type"], "type 期望 0x01，实际 0x%02X" % pkt.type
        assert pkt.seq == HR_EXPECT["seq"], "seq 期望 %d，实际 %d" % (HR_EXPECT["seq"], pkt.seq)
        assert len(pkt.wave) == HR_EXPECT["n_points"], \
            "点数期望 %d，实际 %d" % (HR_EXPECT["n_points"], len(pkt.wave))
        assert abs(pkt.wave[0] - HR_EXPECT["first_point"]) < 1e-6, \
            "首点期望 %.0f(0x257F)，实际 %.0f" % (HR_EXPECT["first_point"], pkt.wave[0])
        self.log_info("心率包字段断言通过：seq=%d %d点 首点=%.0f"
                      % (pkt.seq, len(pkt.wave), pkt.wave[0]))

    def assert_algo_packet(self, pkt):
        assert pkt.has_algo, "0x06 包 has_algo 应为 true"
        assert pkt.bed_state == ALGO_EXPECT["bed_state"], \
            "bed_state 期望 %d，实际 %d" % (ALGO_EXPECT["bed_state"], pkt.bed_state)
        assert pkt.signal_quality == ALGO_EXPECT["signal_quality"], \
            "signal_quality 期望 %d，实际 %d" % (ALGO_EXPECT["signal_quality"], pkt.signal_quality)
        assert pkt.dev_hr == ALGO_EXPECT["dev_hr"], \
            "dev_hr 期望 %d，实际 %d" % (ALGO_EXPECT["dev_hr"], pkt.dev_hr)
        assert pkt.dev_resp == ALGO_EXPECT["dev_resp"], \
            "dev_resp 期望 %d，实际 %d" % (ALGO_EXPECT["dev_resp"], pkt.dev_resp)
        self.log_info("算法包字段断言通过：hr=%d resp=%d q=%d bed=%d"
                      % (pkt.dev_hr, pkt.dev_resp, pkt.signal_quality, pkt.bed_state))

    # ---- HRV 指标范围断言（提测单 VFLM-3） ----
    def assert_hrv_ranges(self, hrv):
        assert hrv.ok, "hrv 未出结果：%s" % hrv.message
        assert 40.0 <= hrv.hr_bpm <= 180.0, "hr_bpm=%.1f 越界 40-180" % hrv.hr_bpm
        assert 300.0 <= hrv.mean_rr_ms <= 1500.0, \
            "mean_rr_ms=%.1f 越界 300-1500" % hrv.mean_rr_ms
        assert 2.0 <= hrv.sdnn_ms <= 180.0, "sdnn_ms=%.1f 越界 2-180" % hrv.sdnn_ms
        assert 1.0 <= hrv.rmssd_ms <= 150.0, "rmssd_ms=%.1f 越界 1-150" % hrv.rmssd_ms
        assert hrv.n_beats >= 10, "n_beats=%d < 10" % hrv.n_beats
        assert 0.0 <= hrv.t_end, "t_end=%.1f 非法" % hrv.t_end
        self.log_info("HRV 指标范围断言通过：HR=%.1f SDNN=%.1f 拍=%d t_end=%.1f"
                      % (hrv.hr_bpm, hrv.sdnn_ms, hrv.n_beats, hrv.t_end))

    def assert_monotonic_t_end(self, t_seq: List[float]):
        assert len(t_seq) >= 2, "更新点不足：%d" % len(t_seq)
        increasing = all(b > a for a, b in zip(t_seq, t_seq[1:]))
        assert increasing, "t_end 非单调递增：%s" % t_seq
        self.log_info("t_end 单调递增断言通过：%s" % ["%.1f" % t for t in t_seq])

    # ---- V1.0.1 新增：版本 / 参数 / IntReply 断言 ----
    def assert_version(self, ver, expected_version: str = "V1.0.1"):
        """校验 GetVersion 返回：version 语义化版本号、build_time ISO 8601、description 含「双窗」。"""
        import re as _re
        import datetime as _dt
        assert ver.version, "version 为空"
        assert _re.match(r"^V?\d+\.\d+\.\d+$", ver.version), \
            "version 格式异常：%r" % ver.version
        assert ver.version == expected_version, \
            "version 期望 %s，实际 %s" % (expected_version, ver.version)
        try:
            _dt.datetime.fromisoformat(ver.build_time)
        except ValueError:
            raise AssertionError("build_time 非 ISO 8601：%r" % ver.build_time)
        assert "双窗" in ver.description, \
            "description 未含「双窗」：%r" % ver.description
        self.log_info("版本断言通过：%s build=%s" % (ver.version, ver.build_time))

    def assert_params_default(self, params, expected: dict = None):
        """校验 GetParams 返回值等于出厂默认（expected 缺省用 PARAM_DEFAULTS）。"""
        expected = expected or PARAM_DEFAULTS
        assert params.ok, "GetParams.ok=false：%s" % params.message
        for k, v in expected.items():
            actual = getattr(params, k)
            if isinstance(v, float):
                assert abs(actual - v) < 1e-9, \
                    "%s 默认值期望 %.2f，实际 %.2f" % (k, v, actual)
            else:
                assert actual == v, \
                    "%s 默认值期望 %r，实际 %r" % (k, v, actual)
        self.log_info("GetParams 出厂默认值全部正确")

    def assert_int_reply(self, reply, expected_value: int = None):
        """校验 IntReply：ok=true，若传 expected_value 则同时比对 value。"""
        assert reply.ok, "IntReply.ok=false：%s" % reply.message
        if expected_value is not None:
            assert reply.value == expected_value, \
                "value 期望 %d，实际 %d" % (expected_value, reply.value)
        self.log_info("IntReply 断言通过：value=%d" % reply.value)


# ==============================================================================
# 真实数据文件加载工具（供 BcgBusiness 三条通路与 pytest 用例调用）
# ==============================================================================

#: 设备 BCG 默认采集频率（协议 3.4.1 节 PARAM_CODE_BCG_FREQ=0x09）
DEVICE_BCG_FS_DEFAULT = 64.0


def load_hex_lines(path: str) -> List[str]:
    """从 hex 报文日志文件中提取每条 hex 串。

    支持两种格式：
    1. ``data = <hex>``   — client_demo.py load_hex 用的抓取格式（空格/换行/0x 前缀容忍）
    2. ``<ts> hh:mm:ss <hex> -1 -1``  — datas/*/*床垫/枕头-ecg.txt 的 timestamp + hex 行

    返回 list[str]，每条即一次 ``PushRawData`` 的 ``data`` 字段；不含 hex 内容的行跳过。
    """
    hexes: List[str] = []
    if not path or not os.path.isfile(path):
        return hexes
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            # 格式 1: data = <hex>
            m = re.search(r"data\s*=\s*([0-9a-fA-F]+)", line)
            if m:
                hexes.append(re.sub(r"[^0-9a-fA-F]", "", m.group(1)))
                continue
            # 格式 2: <ts> hh:mm:ss <hex> -1 -1
            #         先跳过前两列（timestamp 和 hh:mm:ss），从第 3 列起取 hex
            parts = line.split()
            if len(parts) >= 4:
                candidate = parts[2]
                # 候选列必须以 0x 包类型开头 + LENGTH 字节 + ...（至少 4 个 hex 字符）
                if re.match(r"^[0-9a-fA-F]{4,}$", candidate):
                    hexes.append(candidate.lower())
    return hexes


def load_ecg_file(path: str) -> List[str]:
    """解析 datas/*/*床垫/枕头-ecg.txt 专用快捷入口，等价于 load_hex_lines。

    额外做校验：解析结果里至少有一条 0x01 心率包或 0x06 算法包才视为有效。
    """
    hexes = load_hex_lines(path)
    if hexes:
        has_hr = any(h.startswith("01") for h in hexes)
        has_algo = any(h.startswith("06") for h in hexes)
        if not (has_hr or has_algo):
            raise ValueError("ecg 文件 %s 里未发现 0x01 心率包或 0x06 算法包" % path)
    return hexes


def load_vitals_file(path: str) -> Tuple[List[float], List[float]]:
    """解析血氧仪 vitals.txt（CMS50E），返回 (hr_list, spo2_list)。

    文件格式：含 # 开头的元信息注释行，数据行为 CSV：
        timestamp,datetime,hr_bpm,spo2_%

    返回两个等长 list（float）；空文件返回 ([], [])。
    """
    hrs: List[float] = []
    spo2s: List[float] = []
    if not path or not os.path.isfile(path):
        return hrs, spo2s
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            cols = [c.strip() for c in line.split(",")]
            if len(cols) < 4:
                continue
            try:
                hrs.append(float(cols[2]))
                spo2s.append(float(cols[3]))
            except ValueError:
                continue
    return hrs, spo2s


def vitals_summary(hrs: List[float], spo2s: List[float]) -> Optional[dict]:
    """把 vitals 时间序列压成一份参考摘要（均值 / 标准差 / 范围），供交叉验证用。

    返回 dict：{mean_hr, std_hr, min_hr, max_hr, mean_spo2, n}；空输入返回 None。
    """
    n = len(hrs)
    if n == 0:
        return None
    import math
    mean_hr = sum(hrs) / n
    variance = sum((x - mean_hr) ** 2 for x in hrs) / n
    return {
        "mean_hr": mean_hr,
        "std_hr": math.sqrt(variance),
        "min_hr": min(hrs),
        "max_hr": max(hrs),
        "mean_spo2": sum(spo2s) / n if spo2s else None,
        "n": n,
    }


def extract_hr_wave_from_hexes(hexes: List[str]) -> np.ndarray:
    """从 hex 报文列表里把所有 0x01 心率包的波形拼起来，返回 numpy float64 数组。

    供 run_segment / run_push_wave 通路使用 —— 这两条通路要的是**浮点波形数组**，
    而 PushRawData 通路要的是**hex 字符串**，两者入口不同。

    依赖 ``bcg_protocol.parse_stream``（被测服务发布目录 releases/v1.0.1/），
    会自动把该目录加到 sys.path。
    """
    import sys as _sys
    import os as _os
    _HERE = _os.path.dirname(_os.path.abspath(__file__))
    _RELEASE = _os.environ.get(
        "BCG_RELEASE_DIR",
        _os.path.normpath(_os.path.join(_HERE, "..", "..", "releases", "v1.0.1")))
    if _RELEASE not in _sys.path:
        _sys.path.insert(0, _RELEASE)
    from bcg_protocol import parse_hex  # noqa: E402
    waves: List[float] = []
    for h in hexes:
        try:
            pkts = parse_hex(h)
        except Exception:
            continue
        for p in pkts:
            if p.get("type") == 0x01 and p.get("wave"):
                waves.extend(p["wave"])
    import numpy as _np
    return _np.asarray(waves, dtype=_np.float64)
