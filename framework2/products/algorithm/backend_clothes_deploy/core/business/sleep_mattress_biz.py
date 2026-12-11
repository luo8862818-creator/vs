# -*- coding: utf-8 -*-
"""床垫睡眠业务（AGLW-4）：床垫整晚睡眠 + 服装/床垫融合睡眠。

调用顺序（get_sleep_for_mattress 内部固化）：
  read_mattress → ClearSleepAlgForMattress → InitSleepAlgForMattress →
  for each row: AddSleepDataForMattress(status=1, 2min/段) →
  GetSleepInfoForMattress → ClearSleepAlgForMattress → 封装
"""
from __future__ import annotations
from types import SimpleNamespace

from core.utils.logger import Logger
from core.utils.sleep_util import load_mattress_csv, load_mattress_processed
from core.model.sleep_info import SleepInfoData
from core.api.config import DEFAULT_MAC


def _empty_sleep(ret: int = -1) -> SleepInfoData:
    """构造一个空的 SleepInfoData（短数据/解析失败时用，避免抛异常）。"""
    return SimpleNamespace(
        ret=ret, score=-1, sleep_ts=0, awake_ts=0, sleep_duration=-1,
        awake_count=0, deep_percent=-1.0, light_percent=-1.0,
        rem_percent=-1.0, awake_percent=-1.0, stages=[])


class SleepMattressBusiness(Logger):
    def __init__(self, api, mac: str = DEFAULT_MAC):
        super().__init__(log_file="logs/sleep_mattress_biz.log", log_mode="simple")
        self.api = api
        self.mac = mac

    def get_sleep_for_mattress(self, username: str, file_path: str):
        """跑一份床垫 csv/processed.txt，返回 SleepInfoData（已自动清理）。

        短数据/空文件容错：行数 < 20 直接返回 ret=-1 的空结果，不抛异常（部署稳定性要求）。
        """
        self.log_info("========== get_sleep_for_mattress ==========")
        self.log_info("username=%s file=%s" % (username, file_path))
        try:
            rows = (load_mattress_processed(file_path) if file_path.endswith(".txt")
                    else load_mattress_csv(file_path))
        except Exception as e:  # noqa: BLE001
            self.log_info("数据解析失败，按无数据处理：%s" % e)
            return _empty_sleep()

        if len(rows) < 20:
            self.log_info("数据过短 %d 行，按无数据处理" % len(rows))
            return _empty_sleep()

        self.api.clear_sleep_alg_for_mattress(username)
        self.api.init_sleep_alg_for_mattress(username)

        for r in rows:
            self.api.add_sleep_data_for_mattress(
                username, self.mac, r["ts_ms"], r["duration_ms"],
                r["hr"], r["resp"], 1, r["quality"],
                r["quiet_percent"], r["body_move_percent"],
                r["p1"], r["p2"])

        resp = self.api.get_sleep_info_for_mattress(username)
        self.api.clear_sleep_alg_for_mattress(username)
        result = SleepInfoData(resp)
        self.log_info("床垫睡眠结果：%s" % result)
        return result

    def get_fused_sleep(self, username: str) -> SleepInfoData:
        return SleepInfoData(self.api.get_fused_sleep_info(username))

    def feed_manual_rows(self, username: str, rows, base_ms: int) -> SleepInfoData:
        """喂手工床垫行（list[dict]），返回结果。"""
        self.api.clear_sleep_alg_for_mattress(username)
        self.api.init_sleep_alg_for_mattress(username)
        for i, r in enumerate(rows):
            self.api.add_sleep_data_for_mattress(
                username, self.mac, base_ms + (i + 1) * 120000, 120000,
                r.get("hr", 70), r.get("resp", 16), 1, r.get("quality", 80),
                r.get("quiet", 90), r.get("move", 10), 0, 0)
        resp = self.api.get_sleep_info_for_mattress(username)
        self.api.clear_sleep_alg_for_mattress(username)
        return SleepInfoData(resp)
