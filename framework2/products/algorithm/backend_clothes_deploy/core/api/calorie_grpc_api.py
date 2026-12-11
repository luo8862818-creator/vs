# -*- coding: utf-8 -*-
"""Calorie 算法 gRPC 接口封装层（对标 core/api/bcg_grpc_api.py）。

职责：只做 gRPC channel/stub 的建立与全部 RPC 的极薄透传。
- 不做业务校验、不吞异常、不记业务日志；
- 参数校验与流程固化在 business 层，结果友好封装在 model 层；
- pb2/pb2_grpc 由被测服务发布目录提供，路径用环境变量 CALORIE_RELEASE_DIR 覆盖。

被测 RPC（proto/calorie_alg.proto，算法库 V1.2.37，共 93 个 Unary）：
    基础 / 卡路里实时 / 按时间戳查询 / 历史数据 / 衣物与设置 /
    服装睡眠 / SC01 睡眠 / 跌倒检测 / 床垫睡眠 / 床垫实时 / 床垫历史 /
    睡醒事件 / 状态统计 / 其他设置
"""
import os
import sys

import grpc

from core.api.config import ADDR, PB2_DIR
if PB2_DIR not in sys.path:
    sys.path.insert(0, PB2_DIR)

import calorie_alg_pb2 as pb            # noqa: E402
import calorie_alg_pb2_grpc as pbg     # noqa: E402


class CalorieGrpcApi:
    """gRPC client 门面：懒加载 channel/stub，方法极薄透传。"""

    def __init__(self, addr: str = "127.0.0.1:50051", timeout: float = 10.0):
        self.addr = addr
        self.timeout = timeout
        self._channel = None
        self._stub = None

    # ---------- 懒加载 ----------
    @property
    def stub(self):
        if self._stub is None:
            self._channel = grpc.insecure_channel(
                self.addr,
                options=[
                    ("grpc.max_receive_message_length", 128 * 1024 * 1024),
                    ("grpc.max_send_message_length", 128 * 1024 * 1024),
                ],
            )
            grpc.channel_ready_future(self._channel).result(timeout=self.timeout)
            self._stub = pbg.CalorieAlgServiceStub(self._channel)
        return self._stub

    def _call(self, method_name, req):
        """统一调用入口：按名取 stub 方法，避免 93 个方法重复样板。"""
        return getattr(self.stub, method_name)(req, timeout=self.timeout)

    # ---------- 5.1 基础信息 ----------
    def get_version(self, username: str = ""):
        return self._call("GetVersion", pb.UserRequest(username=username))

    # ---------- 5.2 卡路里：初始化与上报 ----------
    def init_alg(self, username: str):
        return self._call("InitAlg", pb.InitAlgRequest(username=username))

    def add_data(self, username, mac, ts, temp, humi, status, steps,
                 intensity, realtime_intensity):
        return self._call("AddData", pb.AddDataRequest(
            username=username, mac=mac, ts=ts, temp=temp, humi=humi,
            status=status, steps=steps, intensity=intensity,
            realtime_intensity=realtime_intensity))

    # ---------- 5.3 卡路里：实时查询 ----------
    def get_calories(self, username):
        return self._call("GetCalories", pb.UserRequest(username=username))

    def get_steps(self, username):
        return self._call("GetSteps", pb.UserRequest(username=username))

    def get_status(self, username):
        return self._call("GetStatus", pb.UserRequest(username=username))

    def get_humi(self, username):
        return self._call("GetHumi", pb.UserRequest(username=username))

    def get_temp(self, username):
        return self._call("GetTemp", pb.UserRequest(username=username))

    def get_intensity(self, username):
        return self._call("GetIntensity", pb.UserRequest(username=username))

    def get_realtime_intensity(self, username):
        return self._call("GetRealtimeIntensity", pb.UserRequest(username=username))

    def get_fatigue(self, username):
        return self._call("GetFatigue", pb.UserRequest(username=username))

    def get_pressure(self, username):
        return self._call("GetPressure", pb.UserRequest(username=username))

    # ---------- 5.4 卡路里：按时间戳查询与清理 ----------
    def get_calories_by_ts(self, username, ts):
        return self._call("GetCaloriesByTs", pb.TsRequest(username=username, ts=ts))

    def get_steps_by_ts(self, username, ts):
        return self._call("GetStepsByTs", pb.TsRequest(username=username, ts=ts))

    def get_status_by_ts(self, username, ts):
        return self._call("GetStatusByTs", pb.TsRequest(username=username, ts=ts))

    def get_humi_by_ts(self, username, ts):
        return self._call("GetHumiByTs", pb.TsRequest(username=username, ts=ts))

    def get_temp_by_ts(self, username, ts):
        return self._call("GetTempByTs", pb.TsRequest(username=username, ts=ts))

    def get_intensity_by_ts(self, username, ts):
        return self._call("GetIntensityByTs", pb.TsRequest(username=username, ts=ts))

    def get_realtime_intensity_by_ts(self, username, ts):
        return self._call("GetRealtimeIntensityByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_fatigue_by_ts(self, username, ts):
        return self._call("GetFatigueByTs", pb.TsRequest(username=username, ts=ts))

    def get_pressure_by_ts(self, username, ts):
        return self._call("GetPressureByTs", pb.TsRequest(username=username, ts=ts))

    def clear_data(self, username, ts):
        return self._call("ClearData", pb.ClearDataRequest(username=username, ts=ts))

    def get_used_clothes(self, username, ts):
        return self._call("GetUsedClothes",
                          pb.GetUsedClothesRequest(username=username, ts=ts))

    # ---------- 5.5 历史数据 ----------
    def add_history_data(self, username, mac, ts, temp, humi, status, steps,
                         intensity, realtime_intensity):
        return self._call("AddHistoryData", pb.AddHistoryDataRequest(
            username=username, mac=mac, ts=ts, temp=temp, humi=humi,
            status=status, steps=steps, intensity=intensity,
            realtime_intensity=realtime_intensity))

    def get_history_calories_by_ts(self, username, ts):
        return self._call("GetHistoryCaloriesByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_steps_by_ts(self, username, ts):
        return self._call("GetHistoryStepsByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_status_by_ts(self, username, ts):
        return self._call("GetHistoryStatusByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_humi_by_ts(self, username, ts):
        return self._call("GetHistoryHumiByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_temp_by_ts(self, username, ts):
        return self._call("GetHistoryTempByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_intensity_by_ts(self, username, ts):
        return self._call("GetHistoryIntensityByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_realtime_intensity_by_ts(self, username, ts):
        return self._call("GetHistoryRealtimeIntensityByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_fatigue_by_ts(self, username, ts):
        return self._call("GetHistoryFatigueByTs",
                          pb.TsRequest(username=username, ts=ts))

    def get_history_pressure_by_ts(self, username, ts):
        return self._call("GetHistoryPressureByTs",
                          pb.TsRequest(username=username, ts=ts))

    def clear_history_data(self, username, ts):
        return self._call("ClearHistoryData",
                          pb.ClearDataRequest(username=username, ts=ts))

    # ---------- 5.6 衣物管理与通用设置 ----------
    def get_clothes_num(self, username):
        return self._call("GetClothesNum", pb.UserRequest(username=username))

    def delete_clothes(self, username, mac):
        return self._call("DeleteClothes",
                          pb.DeleteClothesRequest(username=username, mac=mac))

    def get_all_usernames(self):
        return self._call("GetAllUsernames", pb.UserRequest(username=""))

    def set_params(self, code, value):
        return self._call("SetParams", pb.SetParamsRequest(code=code, value=value))

    def humi_to_comfort_level(self, humi):
        return self._call("HumiToComfortLevel",
                          pb.HumiToComfortLevelRequest(humi=humi))

    def set_user_info(self, username, gender, age, height, weight):
        return self._call("SetUserInfo", pb.SetUserInfoRequest(
            username=username, gender=gender, age=age,
            height=height, weight=weight))

    # ---------- 5.7 服装睡眠 ----------
    def init_sleep_alg(self, username):
        return self._call("InitSleepAlg", pb.UserRequest(username=username))

    def add_sleep_stage(self, username, mac, ts, duration, stage,
                        turn_over_num, temp, steps, awake_num, body_move_num):
        return self._call("AddSleepStage", pb.AddSleepStageRequest(
            username=username, mac=mac, ts=ts, duration=duration, stage=stage,
            turn_over_num=turn_over_num, temp=temp, steps=steps,
            awake_num=awake_num, body_move_num=body_move_num))

    def get_sleep_info(self, username):
        return self._call("GetSleepInfo", pb.UserRequest(username=username))

    def clear_sleep_alg(self, username):
        return self._call("ClearSleepAlg", pb.UserRequest(username=username))

    # ---------- 5.8 SC01 睡眠 ----------
    def init_sleep_alg_for_sc01(self, username):
        return self._call("InitSleepAlgForSC01", pb.UserRequest(username=username))

    def add_sleep_stage_for_sc01(self, username, mac, ts, duration,
                                 temp, humi, steps, strength):
        return self._call("AddSleepStageForSC01", pb.AddSleepStageForSC01Request(
            username=username, mac=mac, ts=ts, duration=duration,
            temp=temp, humi=humi, steps=steps, strength=strength))

    def get_sleep_info_for_sc01(self, username):
        return self._call("GetSleepInfoForSC01", pb.UserRequest(username=username))

    def clear_sleep_alg_for_sc01(self, username):
        return self._call("ClearSleepAlgForSC01", pb.UserRequest(username=username))

    # ---------- 5.9 跌倒检测 ----------
    def init_fall_check_alg(self, username):
        return self._call("InitFallCheckAlg", pb.UserRequest(username=username))

    def add_sleep_stage_for_fall_check(self, username, ts, stage):
        return self._call("AddSleepStageForFallCheck",
                          pb.AddSleepStageForFallCheckRequest(
                              username=username, ts=ts, stage=stage))

    def fall_check(self, username, ts, status):
        return self._call("FallCheck",
                          pb.FallCheckRequest(username=username, ts=ts, status=status))

    def clear_fall_check_alg(self, username):
        return self._call("ClearFallCheckAlg", pb.UserRequest(username=username))

    # ---------- 5.10 床垫睡眠 ----------
    def init_sleep_alg_for_mattress(self, username):
        return self._call("InitSleepAlgForMattress",
                          pb.UserRequest(username=username))

    def add_sleep_data_for_mattress(self, username, mac, ts, duration,
                                    hr, resp, status, quality,
                                    quiet_percent, body_move_percent, p1, p2):
        return self._call("AddSleepDataForMattress",
                          pb.AddSleepDataForMattressRequest(
                              username=username, mac=mac, ts=ts, duration=duration,
                              hr=hr, resp=resp, status=status, quality=quality,
                              quiet_percent=quiet_percent,
                              body_move_percent=body_move_percent, p1=p1, p2=p2))

    def get_sleep_info_for_mattress(self, username):
        return self._call("GetSleepInfoForMattress",
                          pb.UserRequest(username=username))

    def clear_sleep_alg_for_mattress(self, username):
        return self._call("ClearSleepAlgForMattress",
                          pb.UserRequest(username=username))

    def get_fused_sleep_info(self, username):
        return self._call("GetFusedSleepInfo", pb.UserRequest(username=username))

    # ---------- 5.11 床垫实时数据 ----------
    def mattress_clear_data(self, username, ts):
        return self._call("MattressClearData",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_add_data(self, username, mac, ts, hr, resp, status,
                         quality, sbp, dbp):
        return self._call("MattressAddData", pb.MattressAddDataRequest(
            username=username, mac=mac, ts=ts, hr=hr, resp=resp, status=status,
            quality=quality, sbp=sbp, dbp=dbp))

    def mattress_add_hrv(self, username, mac, ts, hrv, quality):
        return self._call("MattressAddHrv", pb.MattressAddHrvRequest(
            username=username, mac=mac, ts=ts, hrv=hrv, quality=quality))

    def mattress_add_sleep_stage(self, username, mac, ts, stage):
        return self._call("MattressAddSleepStage", pb.MattressAddSleepStageRequest(
            username=username, mac=mac, ts=ts, stage=stage))

    def mattress_get_hrv(self, username, ts):
        return self._call("MattressGetHrv",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_hrv_quality(self, username, ts):
        return self._call("MattressGetHrvQuality",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_sleep_stage(self, username, ts):
        return self._call("MattressGetSleepStage",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_heart_rate(self, username, ts):
        return self._call("MattressGetHeartRate",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_resp_rate(self, username, ts):
        return self._call("MattressGetRespRate",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_sbp(self, username, ts):
        return self._call("MattressGetSbp",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_dbp(self, username, ts):
        return self._call("MattressGetDbp",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_status(self, username, ts):
        return self._call("MattressGetStatus",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_bp_risk(self, username, ts):
        return self._call("MattressGetBpRisk",
                          pb.MattressTsRequest(username=username, ts=ts))

    # ---------- 5.12 床垫历史数据 ----------
    def mattress_clear_history_data(self, username, ts):
        return self._call("MattressClearHistoryData",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_add_history_data(self, username, mac, ts, hr, resp, status,
                                  quality, sbp, dbp):
        return self._call("MattressAddHistoryData", pb.MattressAddDataRequest(
            username=username, mac=mac, ts=ts, hr=hr, resp=resp, status=status,
            quality=quality, sbp=sbp, dbp=dbp))

    def mattress_add_history_hrv(self, username, mac, ts, hrv, quality):
        return self._call("MattressAddHistoryHrv", pb.MattressAddHrvRequest(
            username=username, mac=mac, ts=ts, hrv=hrv, quality=quality))

    def mattress_add_history_sleep_stage(self, username, mac, ts, stage):
        return self._call("MattressAddHistorySleepStage",
                          pb.MattressAddSleepStageRequest(
                              username=username, mac=mac, ts=ts, stage=stage))

    def mattress_get_history_hrv(self, username, ts):
        return self._call("MattressGetHistoryHrv",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_hrv_quality(self, username, ts):
        return self._call("MattressGetHistoryHrvQuality",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_sleep_stage(self, username, ts):
        return self._call("MattressGetHistorySleepStage",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_heart_rate(self, username, ts):
        return self._call("MattressGetHistoryHeartRate",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_resp_rate(self, username, ts):
        return self._call("MattressGetHistoryRespRate",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_sbp(self, username, ts):
        return self._call("MattressGetHistorySbp",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_dbp(self, username, ts):
        return self._call("MattressGetHistoryDbp",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_status(self, username, ts):
        return self._call("MattressGetHistoryStatus",
                          pb.MattressTsRequest(username=username, ts=ts))

    def mattress_get_history_bp_risk(self, username, ts):
        return self._call("MattressGetHistoryBpRisk",
                          pb.MattressTsRequest(username=username, ts=ts))

    # ---------- 5.13 睡醒事件 ----------
    def get_wake_up_event(self, username):
        return self._call("GetWakeUpEvent", pb.UserRequest(username=username))

    # ---------- 5.14 状态统计 ----------
    def init_status_statistic_alg(self, username):
        return self._call("InitStatusStatisticAlg",
                          pb.UserRequest(username=username))

    def add_cache_data_for_status_statistic(self, username, mac, st, ed, stage,
                                           turn_over_num, temp, steps,
                                           awake_num, body_move_num):
        return self._call("AddCacheDataForStatusStatistic",
                          pb.AddCacheDataForStatusStatisticRequest(
                              username=username, mac=mac, st=st, ed=ed, stage=stage,
                              turn_over_num=turn_over_num, temp=temp, steps=steps,
                              awake_num=awake_num, body_move_num=body_move_num))

    def get_status_info(self, username):
        return self._call("GetStatusInfo", pb.UserRequest(username=username))

    def clear_status_statistic_alg(self, username):
        return self._call("ClearStatusStatisticAlg",
                          pb.UserRequest(username=username))

    # ---------- 5.15 其他设置 ----------
    def set_time_zone(self, username, tz):
        return self._call("SetTimeZone",
                          pb.SetTimeZoneRequest(username=username, tz=tz))

    def set_sync_time(self, username, ts_list):
        return self._call("SetSyncTime",
                          pb.SetSyncTimeRequest(
                              username=username, ts_list=list(ts_list)))

    def set_user_type(self, username, user_type):
        return self._call("SetUserType",
                          pb.SetUserTypeRequest(username=username,
                                                user_type=user_type))

    def add_prone_sleeping(self, username, mac, ts, duration):
        return self._call("AddProneSleeping", pb.AddProneSleepingRequest(
            username=username, mac=mac, ts=ts, duration=duration))

    def get_prone_sleeping_count(self, username):
        return self._call("GetProneSleepingCount",
                          pb.UserRequest(username=username))


# 模块级单例（对标 core/api/__init__.py 的 vs_api 懒加载门面）
_api = None


def get_calorie_api(addr: str = "127.0.0.1:50051") -> CalorieGrpcApi:
    global _api
    if _api is None:
        _api = CalorieGrpcApi(addr=addr)
    return _api
