# -*- coding: utf-8 -*-
"""用户设置业务（AGLW-7）：时区、用户类型、算法参数、舒适度、用户信息。"""
from __future__ import annotations

from core.utils.logger import Logger
from core.model.scalar_data import IntData, StringData


class SettingsBusiness(Logger):
    def __init__(self, api):
        super().__init__(log_file="logs/settings_biz.log", log_mode="simple")
        self.api = api

    def set_timezone(self, username, timezone=8) -> IntData:
        return IntData(self.api.set_time_zone(username, timezone))

    def set_clothes_type(self, username, clothes_type=0) -> IntData:
        return IntData(self.api.set_user_type(username, clothes_type))

    def set_params(self, username, code, value) -> IntData:
        """SetParams(code, value)，成功返回 1，失败返回 0。"""
        return IntData(self.api.set_params(code, value))

    def get_humi_to_comfort_level(self, humi: int) -> IntData:
        return IntData(self.api.humi_to_comfort_level(humi))

    def update_user_info(self, username, gender=0, age=25, height=170,
                         weight=65) -> IntData:
        return IntData(self.api.set_user_info(username, gender, age, height, weight))

    def get_prone_sleeping_count(self, username) -> IntData:
        return IntData(self.api.get_prone_sleeping_count(username))

    def add_prone_sleeping(self, username, ts, duration=300, mac=None) -> IntData:
        return IntData(self.api.add_prone_sleeping(username, mac or "AA:BB:CC:DD:EE:FF", ts, duration))

    def set_sync_time(self, username, ts_list) -> IntData:
        return IntData(self.api.set_sync_time(username, ts_list))

    def get_sleep_clothes_version(self) -> StringData:
        return StringData(self.api.get_version())
