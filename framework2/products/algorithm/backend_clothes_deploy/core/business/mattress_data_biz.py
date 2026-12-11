# -*- coding: utf-8 -*-
"""床垫实时/历史生理数据业务（AGLW-5）。

真实 api 方法：
  mattress_add_data(username, mac, ts, hr, resp, status, quality, sbp, dbp)
  mattress_get_heart_rate/resp_rate/hrv/hrv_quality/sleep_stage/sbp/dbp/status/bp_risk (username, ts)
  mattress_add_history_data + mattress_get_history_* (username, ts)
  mattress_clear_data / mattress_clear_history_data
"""
from __future__ import annotations

from core.utils.logger import Logger
from core.model.scalar_data import IntData
from core.api.config import DEFAULT_MAC


class MattressDataBusiness(Logger):
    def __init__(self, api, mac: str = DEFAULT_MAC):
        super().__init__(log_file="logs/mattress_data_biz.log", log_mode="simple")
        self.api = api
        self.mac = mac

    def add_data(self, username, ts, hr=70, resp=16, status=1, quality=80,
                 sbp=120, dbp=80) -> IntData:
        return IntData(self.api.mattress_add_data(
            username, self.mac, ts, hr, resp, status, quality, sbp, dbp))

    def add_hrv(self, username, ts, hrv=45, quality=80) -> IntData:
        return IntData(self.api.mattress_add_hrv(
            username, self.mac, ts, hrv, quality))

    def add_sleep_stage(self, username, ts, stage=2) -> IntData:
        return IntData(self.api.mattress_add_sleep_stage(
            username, self.mac, ts, stage))

    def add_history_data(self, username, ts, hr=70, resp=16, status=1, quality=80,
                         sbp=120, dbp=80) -> IntData:
        return IntData(self.api.mattress_add_history_data(
            username, self.mac, ts, hr, resp, status, quality, sbp, dbp))

    def add_history_hrv(self, username, ts, hrv=45, quality=80) -> IntData:
        return IntData(self.api.mattress_add_history_hrv(
            username, self.mac, ts, hrv, quality))

    def add_history_sleep_stage(self, username, ts, stage=2) -> IntData:
        return IntData(self.api.mattress_add_history_sleep_stage(
            username, self.mac, ts, stage))

    # ---- 实时 9 个查询 ----
    def get_heartrate(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_heart_rate(username, ts))

    def get_respiratory(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_resp_rate(username, ts))

    def get_hrv(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_hrv(username, ts))

    def get_hrv_quality(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_hrv_quality(username, ts))

    def get_sleep_stage(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_sleep_stage(username, ts))

    def get_sbp(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_sbp(username, ts))

    def get_dbp(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_dbp(username, ts))

    def get_status(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_status(username, ts))

    def get_bp_risk(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_bp_risk(username, ts))

    # ---- 历史 9 个查询 ----
    def get_history_heartrate(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_heart_rate(username, ts))

    def get_history_respiratory(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_resp_rate(username, ts))

    def get_history_hrv(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_hrv(username, ts))

    def get_history_hrv_quality(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_hrv_quality(username, ts))

    def get_history_sleep_stage(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_sleep_stage(username, ts))

    def get_history_sbp(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_sbp(username, ts))

    def get_history_dbp(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_dbp(username, ts))

    def get_history_status(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_status(username, ts))

    def get_history_bp_risk(self, username, ts) -> IntData:
        return IntData(self.api.mattress_get_history_bp_risk(username, ts))

    def clear_data(self, username, ts=-1) -> IntData:
        return IntData(self.api.mattress_clear_data(username, ts))

    def clear_history_data(self, username, ts=-1) -> IntData:
        return IntData(self.api.mattress_clear_history_data(username, ts))
