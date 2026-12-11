# -*- coding: utf-8 -*-
"""睡眠领域工具：衣服/床垫数据加载 + 睡眠结果断言。

数据格式完全对齐服务方 selftest_distribution.py：
- 衣服 txt（空格分隔 11 列，首行表头）：
    ts(秒) 日期 时间 状态 温度 湿度 睡眠阶段 翻身 步数 唤醒 体动
- 衣服 csv（逗号分隔 10 列，首行表头，无日期/时间两列）：
    ts(秒) 日期 状态 温度 湿度 睡眠阶段 翻身 步数 唤醒 体动
- 床垫 csv（逗号分隔 9 列，首行表头）：
    ts(秒) 日期 心率 呼吸 质量 安静% 移动% P1 P2
- 床垫睡眠 processed.txt（逗号分隔 9 列无表头）：
    ts(秒) 日期 心率 呼吸 质量 安静% 移动% P1 P2

时间戳统一转毫秒后对外。
"""
from __future__ import annotations

import glob
import os
from datetime import datetime
from typing import Dict, List, Tuple

from core.utils.logger import Logger
from core.api.enums import MATTRESS_NO_DATA  # noqa: F401


def list_clothes_nomal_files() -> List[str]:
    from core.api.config import CLOTHES_NOMAL_DIR
    return sorted(glob.glob(os.path.join(CLOTHES_NOMAL_DIR, "*")))


def list_clothes_nobody_files() -> List[str]:
    from core.api.config import CLOTHES_NOBODY_DIR
    return sorted(glob.glob(os.path.join(CLOTHES_NOBODY_DIR, "*")))


def list_mattress_files() -> List[str]:
    from core.api.config import MATTRESS_DIR
    files = sorted(glob.glob(os.path.join(MATTRESS_DIR, "*.csv")))
    # 过滤掉 start_ts=0 的负样本
    return [f for f in files if "start_ts=0" not in os.path.basename(f)]


def list_mattress_night_files() -> List[str]:
    from core.api.config import MATTRESS_NIGHT_DIR
    return sorted(glob.glob(os.path.join(MATTRESS_NIGHT_DIR, "*-processed.txt")))


def list_mattress_processed_files() -> List[str]:
    from core.api.config import MATTRESS_PROCESSED_DIR
    return sorted(glob.glob(os.path.join(MATTRESS_PROCESSED_DIR, "*-processed.txt")))


def load_clothes_sleep_txt(path: str) -> Dict[str, List]:
    """解析衣服睡眠 txt，返回 {'ts':[秒],'status':[],'temp':[],'humi':[],
    'stage':[],'turn_over_num':[],'steps':[],'awake_num':[],'body_move_num':[]}。

    列序（11 列空格分隔，跳过表头；日期/时间各占一列）：
      col0=ts(秒) col1=日期 col2=时间 col3=status col4=temp col5=humi
      col6=stage col7=turn_over col8=steps col9=awake col10=body_move
    steps 为累计运动量，喂入时由 biz 做相邻差分。
    """
    info = {"ts": [], "status": [], "temp": [], "humi": [], "stage": [],
            "turn_over_num": [], "steps": [], "awake_num": [],
            "body_move_num": []}
    if not path or not os.path.isfile(path):
        return info
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in lines[1:]:  # 跳过表头
        parts = line.split()
        if len(parts) < 11 or not parts[0].isdigit():
            continue
        try:
            info["ts"].append(int(parts[0]))
            info["status"].append(int(parts[3]))
            info["temp"].append(float(parts[4]))
            info["humi"].append(int(parts[5]))
            info["stage"].append(int(parts[6]))
            info["turn_over_num"].append(int(parts[7]))
            info["steps"].append(int(parts[8]))
            info["awake_num"].append(int(parts[9]))
            info["body_move_num"].append(int(parts[10]))
        except (ValueError, IndexError):
            continue
    return info


def load_clothes_sleep_csv(path: str) -> Dict[str, List]:
    """解析衣服睡眠 csv（10 列逗号分隔，跳过表头，无日期/时间两列）。

    列序：
      col0=ts(秒) col1=日期 col2=status col3=temp col4=humi
      col5=stage col6=turn_over col7=steps col8=awake col9=body_move
    """
    info = {"ts": [], "status": [], "temp": [], "humi": [], "stage": [],
            "turn_over_num": [], "steps": [], "awake_num": [],
            "body_move_num": []}
    if not path or not os.path.isfile(path):
        return info
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in lines[1:]:  # 跳过表头
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 10:
            continue
        try:
            info["ts"].append(int(float(parts[0])))
            info["status"].append(int(float(parts[2])))
            info["temp"].append(float(parts[3]))
            info["humi"].append(int(float(parts[4])))
            info["stage"].append(int(float(parts[5])))
            info["turn_over_num"].append(int(float(parts[6])))
            info["steps"].append(int(float(parts[7])))
            info["awake_num"].append(int(float(parts[8])))
            info["body_move_num"].append(int(float(parts[9])))
        except (ValueError, IndexError):
            continue
    return info


def load_clothes_sleep_auto(path: str) -> Dict[str, List]:
    """按扩展名自动选 txt/csv 解析。"""
    if path.endswith(".csv"):
        return load_clothes_sleep_csv(path)
    return load_clothes_sleep_txt(path)


def load_mattress_csv(path: str) -> List[Dict]:
    """解析床垫 csv（9 列逗号分隔，首行表头）。

    返回 list[dict]，ts 已转毫秒，duration_ms 固定 120s。
    """
    rows: List[Dict] = []
    if not path or not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in lines[1:]:  # 跳过表头
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 9:
            continue
        try:
            ts_s = int(float(parts[0]))
            hr = int(float(parts[2]))
            resp = int(float(parts[3]))
            quality = int(float(parts[4]))
            quiet = min(100, max(0, int(float(parts[5]))))
            move = min(100, max(0, int(float(parts[6]))))
            p1 = int(float(parts[7]))
            p2 = int(float(parts[8]))
            rows.append({
                "ts_ms": ts_s * 1000, "duration_ms": 120 * 1000,
                "hr": hr, "resp": resp, "quality": quality,
                "quiet_percent": quiet, "body_move_percent": move,
                "p1": p1, "p2": p2,
            })
        except (ValueError, IndexError):
            continue
    rows.sort(key=lambda r: r["ts_ms"])
    # 去重
    deduped, last = [], None
    for r in rows:
        if r["ts_ms"] != last:
            deduped.append(r)
            last = r["ts_ms"]
    return deduped


def load_mattress_processed(path: str) -> List[Dict]:
    """解析床垫睡眠 processed.txt（9 列逗号无表头，同 load_mattress_csv 列序）。"""
    rows: List[Dict] = []
    if not path or not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 9:
                continue
            try:
                ts_s = int(float(parts[0]))
                hr = int(float(parts[2]))
                resp = int(float(parts[3]))
                quality = int(parts[4])
                quiet = int(parts[5])
                move = int(parts[6])
                p1 = int(parts[7])
                p2 = int(parts[8])
                rows.append({
                    "ts_ms": ts_s * 1000, "duration_ms": 120 * 1000,
                    "hr": hr, "resp": resp, "quality": quality,
                    "quiet_percent": quiet, "body_move_percent": move,
                    "p1": p1, "p2": p2,
                })
            except (ValueError, IndexError):
                continue
    rows.sort(key=lambda r: r["ts_ms"])
    deduped, last = [], None
    for r in rows:
        if r["ts_ms"] != last:
            deduped.append(r)
            last = r["ts_ms"]
    return deduped


class SleepAssert(Logger):
    """睡眠结果领域断言。"""

    def __init__(self):
        super().__init__(log_file="logs/sleep_assert.log", log_level="DEBUG",
                         log_mode="simple")

    def assert_sleep_ok(self, sleep, min_stages: int = 1):
        """正常夜晚：ret=0、有阶段、占比和≈1。"""
        assert sleep.ret == 0, "GetSleepInfo.ret=%d 非 0" % sleep.ret
        assert len(sleep.stages) >= min_stages, \
            "睡眠阶段数 %d < %d" % (len(sleep.stages), min_stages)
        total = sleep.awake_percent + sleep.rem_percent \
            + sleep.light_percent + sleep.deep_percent
        assert abs(total - 1.0) < 0.05, \
            "占比和 %.3f 偏离 1.0" % total
        assert 0 <= sleep.score <= 100, \
            "score=%d 不在 0~100" % sleep.score
        self.log_info("睡眠结果通过：score=%d stages=%d 占比和=%.3f"
                      % (sleep.score, len(sleep.stages), total))

    def assert_sleep_no_data(self, sleep):
        """无人负样本/清理后：ret=0 但无有效睡眠（score<=0 或时长<10min 或无阶段）。"""
        if sleep.ret != 0:
            self.log_info("无睡眠通过：ret=%d" % sleep.ret)
            return
        no_sleep = (sleep.score <= 0
                    or sleep.sleep_duration < 600_000
                    or len(sleep.stages) == 0)
        assert no_sleep, \
            "期望无睡眠，实际 ret=0 score=%d dur=%dms stages=%d" % (
                sleep.score, sleep.sleep_duration, len(sleep.stages))
        self.log_info("无睡眠通过：ret=0 score=%d stages=%d" % (
            sleep.score, len(sleep.stages)))

    def assert_mattress_no_data(self, reply, what: str = ""):
        assert reply.value == MATTRESS_NO_DATA, \
            "%s：无数据期望 %d，实际 %r" % (what, MATTRESS_NO_DATA, reply.value)

    # ---- 分布合理性阈值（对齐 V1.2.37 自测报告 4.4 节）----
    TST_H = (3.0, 12.0)
    DEEP_PCT = (5.0, 35.0)
    LIGHT_PCT = (35.0, 75.0)
    REM_PCT = (10.0, 35.0)
    AWAKE_PCT_MAX = 25.0

    def assert_sleep_distribution(self, sleep):
        """分布合理性全套断言：TST/各期占比/段数。

        入睡/起床时刻因数据日期而异，不硬断言；此处只查算法输出量是否在生理合理区间。
        """
        assert sleep.ret == 0, "分布断言：ret=%d" % sleep.ret
        tst_h = sleep.sleep_duration / 3_600_000.0
        assert self.TST_H[0] <= tst_h <= self.TST_H[1], \
            "TST %.2fh 不在 [3,12]h" % tst_h
        deep = sleep.deep_percent * 100
        light = sleep.light_percent * 100
        rem = sleep.rem_percent * 100
        awake = sleep.awake_percent * 100
        assert self.DEEP_PCT[0] <= deep <= self.DEEP_PCT[1], \
            "深睡 %.1f%% 不在 [5,35]%%" % deep
        assert self.LIGHT_PCT[0] <= light <= self.LIGHT_PCT[1], \
            "浅睡 %.1f%% 不在 [35,75]%%" % light
        assert self.REM_PCT[0] <= rem <= self.REM_PCT[1], \
            "REM %.1f%% 不在 [10,35]%%" % rem
        assert awake <= self.AWAKE_PCT_MAX, \
            "清醒 %.1f%% 超过 25%%" % awake
        assert len(sleep.stages) >= 2, \
            "分期段数 %d < 2" % len(sleep.stages)
        self.log_info(
            "分布合理通过：TST=%.2fh deep=%.1f%% light=%.1f%% rem=%.1f%% awake=%.1f%% stages=%d"
            % (tst_h, deep, light, rem, awake, len(sleep.stages)))
