# -*- coding: utf-8 -*-
"""状态统计业务（AGLW-7）。

调用顺序：init_status_statistic_alg → add_cache_data_for_status_statistic → get_status_info
"""
from __future__ import annotations

from core.utils.logger import Logger
from core.model.status_statistic_data import StatusInfoListData
from core.model.scalar_data import IntData
from core.api.config import DEFAULT_MAC


class StatusStatisticBusiness(Logger):
    def __init__(self, api, mac: str = DEFAULT_MAC):
        super().__init__(log_file="logs/status_statistic_biz.log", log_mode="simple")
        self.api = api
        self.mac = mac

    def init(self, username) -> IntData:
        return IntData(self.api.init_status_statistic_alg(username))

    def add_cache(self, username, st, ed, stage=2, turn_over_num=0, temp=36.5,
                  steps=0, awake_num=0, body_move_num=0) -> IntData:
        return IntData(self.api.add_cache_data_for_status_statistic(
            username, self.mac, st, ed, stage, turn_over_num, temp, steps,
            awake_num, body_move_num))

    def get_status_statistic(self, username) -> StatusInfoListData:
        return StatusInfoListData(self.api.get_status_info(username))

    def clear(self, username) -> IntData:
        return IntData(self.api.clear_status_statistic_alg(username))
