# -*- coding: utf-8 -*-
"""卡路里业务（AGLW-2）：实时上报/查询、历史数据、清理、衣物管理。

调用顺序（每个方法内部固化）：
  init_alg → add_data 循环 → get_xxx / get_xxx_by_ts → clear_data
"""
from __future__ import annotations

import time

from core.utils.logger import Logger
from core.model.scalar_data import IntData, FloatData, StringData
from core.api.config import DEFAULT_MAC


class CalorieBusiness(Logger):
    def __init__(self, api, mac: str = DEFAULT_MAC):
        super().__init__(log_file="logs/calorie_biz.log", log_mode="simple")
        self.api = api
        self.mac = mac

    # ---- 初始化与上报 ----
    def init_alg(self, username: str) -> IntData:
        d = IntData(self.api.init_alg(username))
        self.log_info("InitAlg(%s) -> %s" % (username, d))
        return d

    def add_data(self, username, ts, temp=36.5, humi=50, status=0,
                 steps=0, intensity=0, realtime_intensity=0) -> IntData:
        return IntData(self.api.add_data(
            username, self.mac, ts, temp, humi, status, steps,
            intensity, realtime_intensity))

    def add_history_data(self, username, ts, temp=36.0, humi=55, status=0,
                         steps=0, intensity=0, realtime_intensity=0) -> IntData:
        return IntData(self.api.add_history_data(
            username, self.mac, ts, temp, humi, status, steps,
            intensity, realtime_intensity))

    # ---- 实时查询 ----
    def get_calories(self, username) -> IntData:
        return IntData(self.api.get_calories(username))

    def get_steps(self, username) -> IntData:
        return IntData(self.api.get_steps(username))

    def get_status(self, username) -> IntData:
        return IntData(self.api.get_status(username))

    def get_humi(self, username) -> IntData:
        return IntData(self.api.get_humi(username))

    def get_temp(self, username) -> FloatData:
        return FloatData(self.api.get_temp(username))

    def get_intensity(self, username) -> IntData:
        return IntData(self.api.get_intensity(username))

    def get_realtime_intensity(self, username) -> IntData:
        return IntData(self.api.get_realtime_intensity(username))

    def get_fatigue(self, username) -> IntData:
        return IntData(self.api.get_fatigue(username))

    def get_pressure(self, username) -> IntData:
        return IntData(self.api.get_pressure(username))

    # ---- 按时间戳查询 ----
    def get_calories_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_calories_by_ts(username, ts))

    def get_steps_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_steps_by_ts(username, ts))

    def get_status_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_status_by_ts(username, ts))

    def get_humi_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_humi_by_ts(username, ts))

    def get_temp_by_ts(self, username, ts) -> FloatData:
        return FloatData(self.api.get_temp_by_ts(username, ts))

    def get_intensity_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_intensity_by_ts(username, ts))

    def get_realtime_intensity_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_realtime_intensity_by_ts(username, ts))

    def get_fatigue_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_fatigue_by_ts(username, ts))

    def get_pressure_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_pressure_by_ts(username, ts))

    # ---- 历史按时间戳查询 ----
    def get_history_calories_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_calories_by_ts(username, ts))

    def get_history_steps_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_steps_by_ts(username, ts))

    def get_history_status_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_status_by_ts(username, ts))

    def get_history_humi_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_humi_by_ts(username, ts))

    def get_history_temp_by_ts(self, username, ts) -> FloatData:
        return FloatData(self.api.get_history_temp_by_ts(username, ts))

    def get_history_intensity_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_intensity_by_ts(username, ts))

    def get_history_realtime_intensity_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_realtime_intensity_by_ts(username, ts))

    def get_history_fatigue_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_fatigue_by_ts(username, ts))

    def get_history_pressure_by_ts(self, username, ts) -> IntData:
        return IntData(self.api.get_history_pressure_by_ts(username, ts))

    # ---- 清理 ----
    def clear_data(self, username, ts=-1) -> IntData:
        return IntData(self.api.clear_data(username, ts))

    def clear_history_data(self, username, ts=-1) -> IntData:
        return IntData(self.api.clear_history_data(username, ts))

    # ---- 衣物管理 ----
    def get_clothes_num(self, username) -> IntData:
        return IntData(self.api.get_clothes_num(username))

    def delete_clothes(self, username, mac=None) -> IntData:
        return IntData(self.api.delete_clothes(username, mac or self.mac))

    def get_all_usernames(self) -> StringData:
        return StringData(self.api.get_all_usernames())

    def get_used_clothes(self, username, ts) -> StringData:
        return StringData(self.api.get_used_clothes(username, ts))

    # ---- 便捷：喂一段数据并返回基准时间 ----
    def feed_realtime(self, username: str, n: int = 5, step_ms: int = 60000):
        """初始化并连续喂 n 段实时数据，返回起始毫秒时间戳。"""
        self.init_alg(username)
        base = int(time.time() // 60 * 60 * 1000)
        for i in range(n):
            self.add_data(username, base + (i + 1) * step_ms,
                          steps=10 * (i + 1), intensity=i, humi=50, temp=36.5)
        return base
