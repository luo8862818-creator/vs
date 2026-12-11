# -*- coding: utf-8 -*-
"""业务门面：懒加载单例，按域挂 use_xxx（对标 backend_clothes 的 vs_api）。

用法：
  from core.business import biz
  biz.use_calorie.init_alg(u)
  biz.use_sleep_clothes.get_sleep_for_clothes(u, file)
"""
from core.api.calorie_grpc_api import CalorieGrpcApi
from .calorie_biz import CalorieBusiness
from .sleep_clothes_biz import SleepClothesBusiness
from .sleep_mattress_biz import SleepMattressBusiness
from .mattress_data_biz import MattressDataBusiness
from .fall_check_biz import FallCheckBusiness
from .status_statistic_biz import StatusStatisticBusiness
from .settings_biz import SettingsBusiness


class _LazyBiz:
    def __init__(self):
        self._api = None
        self._calorie = None
        self._sleep_clothes = None
        self._sleep_mattress = None
        self._mattress_data = None
        self._fall_check = None
        self._status_statistic = None
        self._settings = None

    @property
    def api(self) -> CalorieGrpcApi:
        if self._api is None:
            self._api = CalorieGrpcApi()
        return self._api

    @property
    def use_calorie(self) -> CalorieBusiness:
        if self._calorie is None:
            self._calorie = CalorieBusiness(self.api)
        return self._calorie

    @property
    def use_sleep_clothes(self) -> SleepClothesBusiness:
        if self._sleep_clothes is None:
            self._sleep_clothes = SleepClothesBusiness(self.api)
        return self._sleep_clothes

    @property
    def use_sleep_mattress(self) -> SleepMattressBusiness:
        if self._sleep_mattress is None:
            self._sleep_mattress = SleepMattressBusiness(self.api)
        return self._sleep_mattress

    @property
    def use_mattress_data(self) -> MattressDataBusiness:
        if self._mattress_data is None:
            self._mattress_data = MattressDataBusiness(self.api)
        return self._mattress_data

    @property
    def use_fall_check(self) -> FallCheckBusiness:
        if self._fall_check is None:
            self._fall_check = FallCheckBusiness(self.api)
        return self._fall_check

    @property
    def use_status_statistic(self) -> StatusStatisticBusiness:
        if self._status_statistic is None:
            self._status_statistic = StatusStatisticBusiness(self.api)
        return self._status_statistic

    @property
    def use_settings(self) -> SettingsBusiness:
        if self._settings is None:
            self._settings = SettingsBusiness(self.api)
        return self._settings


biz = _LazyBiz()

__all__ = ["biz"]
