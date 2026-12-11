# -*- coding: utf-8 -*-
"""跌倒/趴睡业务（AGLW-6）。

调用顺序：init_fall_check_alg → add_sleep_stage_for_fall_check → fall_check(ts,status)
"""
from __future__ import annotations

from core.utils.logger import Logger
from core.model.scalar_data import IntData


class FallCheckBusiness(Logger):
    def __init__(self, api):
        super().__init__(log_file="logs/fall_check_biz.log", log_mode="simple")
        self.api = api

    def init(self, username) -> IntData:
        return IntData(self.api.init_fall_check_alg(username))

    def add_stage(self, username, ts, stage=2) -> IntData:
        return IntData(self.api.add_sleep_stage_for_fall_check(username, ts, stage))

    def fall_check(self, username, ts, status=0) -> IntData:
        return IntData(self.api.fall_check(username, ts, status))

    def clear(self, username) -> IntData:
        return IntData(self.api.clear_fall_check_alg(username))
