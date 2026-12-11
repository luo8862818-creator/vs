"""
server.py
Calorie 算法 gRPC 服务端。
封装 calorie_alg_wrapper (ctypes 调用算法库), 通过 gRPC 暴露给后台调用。
"""
import os
import sys
import logging
from concurrent import futures

import grpc
from grpc_reflection.v1alpha import reflection

# 确保能导入同目录下的 wrapper 与生成的 pb2 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import calorie_alg_wrapper as alg
import calorie_alg_pb2 as pb
import calorie_alg_pb2_grpc as pb_grpc


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("calorie_alg_server")


def _sleep_info_dict_to_pb(d):
    stages = [
        pb.SleepStageInfo(
            start_ts=s["start_ts"],
            stop_ts=s["stop_ts"],
            stage=s["stage"],
            turn_over_num=s["turn_over_num"],
            temp=s["temp"],
            steps=s["steps"],
            awake_num=s["awake_num"],
            body_move_num=s["body_move_num"],
        )
        for s in d.get("sleep_stage_list", [])
    ]
    return pb.SleepInfo(
        score=d["score"],
        sleep_ts=d["sleep_ts"],
        awake_ts=d["awake_ts"],
        sleep_duration=d["sleep_duration"],
        awake_count=d["awake_count"],
        awake_percent=d["awake_percent"],
        rem_percent=d["rem_percent"],
        light_percent=d["light_percent"],
        deep_percent=d["deep_percent"],
        awake_duration=d["awake_duration"],
        rem_duration=d["rem_duration"],
        light_duration=d["light_duration"],
        deep_duration=d["deep_duration"],
        turn_over_num=d["turn_over_num"],
        body_movement_num=d["body_movement_num"],
        sleep_stage_list=stages,
    )


class _ExceptionInterceptor(grpc.ServerInterceptor):
    """拦截 servicer 抛出的异常, 转为规范的 gRPC 错误响应。

    算法库为原生 C/C++ 代码, 偶发内存访问违规(OSError)时,
    若不拦截会以 StatusCode.UNKNOWN 抛出, 后台难以定位。
    此处统一捕获并返回 INTERNAL + 可读错误信息。
    """

    def intercept_service(self, continuation, handler_call_details):
        handler = continuation(handler_call_details)
        if handler is None:
            return None
        if handler.unary_unary:
            original = handler.unary_unary
            def wrapped_unary(request, context):
                try:
                    return original(request, context)
                except OSError as e:
                    logger.error("原生库异常 [%s]: %s", handler_call_details.method, e)
                    context.abort(grpc.StatusCode.INTERNAL,
                                  f"native lib error: {e}")
                except Exception as e:
                    logger.error("服务异常 [%s]: %s", handler_call_details.method, e)
                    context.abort(grpc.StatusCode.INTERNAL,
                                  f"server error: {type(e).__name__}: {e}")
            return grpc.unary_unary_rpc_method_handler(
                wrapped_unary,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )
        return handler


class CalorieAlgServicer(pb_grpc.CalorieAlgServiceServicer):
    """实现 CalorieAlgService 的所有 RPC, 委托给 ctypes wrapper。"""

    # ---------- 基础 ----------
    def GetVersion(self, request, context):
        return pb.StringResponse(value=alg.get_version())

    def InitAlg(self, request, context):
        return pb.IntResponse(value=alg.init_alg(request.username))

    def AddData(self, request, context):
        alg.add_data(
            request.username, request.mac, request.ts, request.temp, request.humi,
            request.status, request.steps, request.intensity, request.realtime_intensity,
        )
        return pb.IntResponse(value=0)

    def GetCalories(self, request, context):
        return pb.IntResponse(value=alg.get_calories(request.username))

    def GetSteps(self, request, context):
        return pb.IntResponse(value=alg.get_steps(request.username))

    def GetStatus(self, request, context):
        return pb.IntResponse(value=alg.get_status(request.username))

    def GetHumi(self, request, context):
        return pb.IntResponse(value=alg.get_humi(request.username))

    def GetTemp(self, request, context):
        return pb.FloatResponse(value=alg.get_temp(request.username))

    def GetIntensity(self, request, context):
        return pb.IntResponse(value=alg.get_intensity(request.username))

    def GetRealtimeIntensity(self, request, context):
        return pb.IntResponse(value=alg.get_realtime_intensity(request.username))

    def GetFatigue(self, request, context):
        return pb.IntResponse(value=alg.get_fatigue(request.username))

    def GetPressure(self, request, context):
        return pb.IntResponse(value=alg.get_pressure(request.username))

    def GetCaloriesByTs(self, request, context):
        return pb.IntResponse(value=alg.get_calories_by_ts(request.username, request.ts))

    def GetStepsByTs(self, request, context):
        return pb.IntResponse(value=alg.get_steps_by_ts(request.username, request.ts))

    def GetStatusByTs(self, request, context):
        return pb.IntResponse(value=alg.get_status_by_ts(request.username, request.ts))

    def GetHumiByTs(self, request, context):
        return pb.IntResponse(value=alg.get_humi_by_ts(request.username, request.ts))

    def GetTempByTs(self, request, context):
        return pb.FloatResponse(value=alg.get_temp_by_ts(request.username, request.ts))

    def GetIntensityByTs(self, request, context):
        return pb.IntResponse(value=alg.get_intensity_by_ts(request.username, request.ts))

    def GetRealtimeIntensityByTs(self, request, context):
        return pb.IntResponse(value=alg.get_realtime_intensity_by_ts(request.username, request.ts))

    def GetFatigueByTs(self, request, context):
        return pb.IntResponse(value=alg.get_fatigue_by_ts(request.username, request.ts))

    def GetPressureByTs(self, request, context):
        return pb.IntResponse(value=alg.get_pressure_by_ts(request.username, request.ts))

    def ClearData(self, request, context):
        return pb.IntResponse(value=alg.clear_data(request.username, request.ts))

    def GetUsedClothes(self, request, context):
        return pb.StringResponse(value=alg.get_used_clothes(request.username, request.ts))

    # ---------- 历史数据 ----------
    def AddHistoryData(self, request, context):
        alg.add_history_data(
            request.username, request.mac, request.ts, request.temp, request.humi,
            request.status, request.steps, request.intensity, request.realtime_intensity,
        )
        return pb.IntResponse(value=0)

    def GetHistoryCaloriesByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_calories_by_ts(request.username, request.ts))

    def GetHistoryStepsByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_steps_by_ts(request.username, request.ts))

    def GetHistoryStatusByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_status_by_ts(request.username, request.ts))

    def GetHistoryHumiByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_humi_by_ts(request.username, request.ts))

    def GetHistoryTempByTs(self, request, context):
        return pb.FloatResponse(value=alg.get_history_temp_by_ts(request.username, request.ts))

    def GetHistoryIntensityByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_intensity_by_ts(request.username, request.ts))

    def GetHistoryRealtimeIntensityByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_realtime_intensity_by_ts(request.username, request.ts))

    def GetHistoryFatigueByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_fatigue_by_ts(request.username, request.ts))

    def GetHistoryPressureByTs(self, request, context):
        return pb.IntResponse(value=alg.get_history_pressure_by_ts(request.username, request.ts))

    def ClearHistoryData(self, request, context):
        return pb.IntResponse(value=alg.clear_history_data(request.username, request.ts))

    def GetClothesNum(self, request, context):
        return pb.IntResponse(value=alg.get_clothes_num(request.username))

    def DeleteClothes(self, request, context):
        return pb.IntResponse(value=alg.delete_clothes(request.username, request.mac))

    def GetAllUsernames(self, request, context):
        return pb.StringResponse(value=alg.get_all_usernames())

    def SetParams(self, request, context):
        return pb.IntResponse(value=alg.set_params(request.code, request.value))

    def HumiToComfortLevel(self, request, context):
        return pb.IntResponse(value=alg.humi_to_comfort_level(request.humi))

    def SetUserInfo(self, request, context):
        return pb.IntResponse(value=alg.set_user_info(
            request.username, request.gender, request.age, request.height, request.weight))

    # ---------- 睡眠算法 ----------
    def InitSleepAlg(self, request, context):
        return pb.IntResponse(value=alg.init_sleep_alg(request.username))

    def AddSleepStage(self, request, context):
        return pb.IntResponse(value=alg.add_sleep_stage(
            request.username, request.mac, request.ts, request.duration, request.stage,
            request.turn_over_num, request.temp, request.steps, request.awake_num, request.body_move_num))

    def GetSleepInfo(self, request, context):
        ret, d = alg.get_sleep_info(request.username)
        return pb.SleepInfoResponse(ret=ret, info=_sleep_info_dict_to_pb(d))

    def ClearSleepAlg(self, request, context):
        return pb.IntResponse(value=alg.clear_sleep_alg(request.username))

    # ---------- SC01 睡眠 ----------
    def InitSleepAlgForSC01(self, request, context):
        return pb.IntResponse(value=alg.init_sleep_alg_for_sc01(request.username))

    def AddSleepStageForSC01(self, request, context):
        return pb.IntResponse(value=alg.add_sleep_stage_for_sc01(
            request.username, request.mac, request.ts, request.duration,
            request.temp, request.humi, request.steps, request.strength))

    def GetSleepInfoForSC01(self, request, context):
        ret, d = alg.get_sleep_info_for_sc01(request.username)
        return pb.SleepInfoResponse(ret=ret, info=_sleep_info_dict_to_pb(d))

    def ClearSleepAlgForSC01(self, request, context):
        return pb.IntResponse(value=alg.clear_sleep_alg_for_sc01(request.username))

    # ---------- 跌倒检测 ----------
    def InitFallCheckAlg(self, request, context):
        return pb.IntResponse(value=alg.init_fall_check_alg(request.username))

    def AddSleepStageForFallCheck(self, request, context):
        return pb.IntResponse(value=alg.add_sleep_stage_for_fall_check_alg(
            request.username, request.ts, request.stage))

    def FallCheck(self, request, context):
        return pb.IntResponse(value=alg.fall_check_alg(
            request.username, request.ts, request.status))

    def ClearFallCheckAlg(self, request, context):
        return pb.IntResponse(value=alg.clear_fall_check_alg(request.username))

    # ---------- 智能床垫 - 睡眠 ----------
    def InitSleepAlgForMattress(self, request, context):
        return pb.IntResponse(value=alg.init_sleep_alg_for_mattress(request.username))

    def AddSleepDataForMattress(self, request, context):
        return pb.IntResponse(value=alg.add_sleep_data_for_mattress(
            request.username, request.mac, request.ts, request.duration,
            request.hr, request.resp, request.status, request.quality,
            request.quiet_percent, request.body_move_percent, request.p1, request.p2))

    def GetSleepInfoForMattress(self, request, context):
        ret, d = alg.get_sleep_info_for_mattress(request.username)
        return pb.SleepInfoResponse(ret=ret, info=_sleep_info_dict_to_pb(d))

    def ClearSleepAlgForMattress(self, request, context):
        return pb.IntResponse(value=alg.clear_sleep_alg_for_mattress(request.username))

    def GetFusedSleepInfo(self, request, context):
        ret, d = alg.get_fused_sleep_info(request.username)
        return pb.SleepInfoResponse(ret=ret, info=_sleep_info_dict_to_pb(d))

    # ---------- 智能床垫 - 数据 ----------
    def MattressClearData(self, request, context):
        return pb.IntResponse(value=alg.mattress_clear_data(request.username, request.ts))

    def MattressAddData(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_data(
            request.username, request.mac, request.ts, request.hr, request.resp,
            request.status, request.quality, request.sbp, request.dbp))

    def MattressAddHrv(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_hrv(
            request.username, request.mac, request.ts, request.hrv, request.quality))

    def MattressAddSleepStage(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_sleep_stage(
            request.username, request.mac, request.ts, request.stage))

    def MattressGetHrv(self, request, context):
        return pb.FloatResponse(value=alg.mattress_get_hrv(request.username, request.ts))

    def MattressGetHrvQuality(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_hrv_quality(request.username, request.ts))

    def MattressGetSleepStage(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_sleep_stage(request.username, request.ts))

    def MattressGetHeartRate(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_heart_rate(request.username, request.ts))

    def MattressGetRespRate(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_resp_rate(request.username, request.ts))

    def MattressGetSbp(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_sbp(request.username, request.ts))

    def MattressGetDbp(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_dbp(request.username, request.ts))

    def MattressGetStatus(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_status(request.username, request.ts))

    def MattressGetBpRisk(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_bp_risk(request.username, request.ts))

    # ---------- 智能床垫 - 历史数据 ----------
    def MattressClearHistoryData(self, request, context):
        return pb.IntResponse(value=alg.mattress_clear_history_data(request.username, request.ts))

    def MattressAddHistoryData(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_history_data(
            request.username, request.mac, request.ts, request.hr, request.resp,
            request.status, request.quality, request.sbp, request.dbp))

    def MattressAddHistoryHrv(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_history_hrv(
            request.username, request.mac, request.ts, request.hrv, request.quality))

    def MattressAddHistorySleepStage(self, request, context):
        return pb.IntResponse(value=alg.mattress_add_history_sleep_stage(
            request.username, request.mac, request.ts, request.stage))

    def MattressGetHistoryHrv(self, request, context):
        return pb.FloatResponse(value=alg.mattress_get_history_hrv(request.username, request.ts))

    def MattressGetHistoryHrvQuality(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_hrv_quality(request.username, request.ts))

    def MattressGetHistorySleepStage(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_sleep_stage(request.username, request.ts))

    def MattressGetHistoryHeartRate(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_heart_rate(request.username, request.ts))

    def MattressGetHistoryRespRate(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_resp_rate(request.username, request.ts))

    def MattressGetHistorySbp(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_sbp(request.username, request.ts))

    def MattressGetHistoryDbp(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_dbp(request.username, request.ts))

    def MattressGetHistoryStatus(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_status(request.username, request.ts))

    def MattressGetHistoryBpRisk(self, request, context):
        return pb.IntResponse(value=alg.mattress_get_history_bp_risk(request.username, request.ts))

    def GetWakeUpEvent(self, request, context):
        return pb.IntResponse(value=alg.get_wake_up_event(request.username))

    # ---------- 状态统计算法 ----------
    def InitStatusStatisticAlg(self, request, context):
        return pb.IntResponse(value=alg.init_status_statistic_alg(request.username))

    def AddCacheDataForStatusStatistic(self, request, context):
        return pb.IntResponse(value=alg.add_cache_data_for_status_statistic_alg(
            request.username, request.mac, request.st, request.ed, request.stage,
            request.turn_over_num, request.temp, request.steps, request.awake_num, request.body_move_num))

    def GetStatusInfo(self, request, context):
        items = alg.get_status_info(request.username)
        return pb.StatusInfoListResponse(list=[
            pb.StatusInfo(st=i["st"], ed=i["ed"], status=i["status"]) for i in items
        ])

    def ClearStatusStatisticAlg(self, request, context):
        return pb.IntResponse(value=alg.clear_status_statistic_alg(request.username))

    # ---------- 设置 ----------
    def SetTimeZone(self, request, context):
        return pb.IntResponse(value=alg.set_time_zone(request.username, request.tz))

    def SetSyncTime(self, request, context):
        return pb.IntResponse(value=alg.set_sync_time(request.username, list(request.ts_list)))

    def SetUserType(self, request, context):
        return pb.IntResponse(value=alg.set_user_type(request.username, request.user_type))

    def AddProneSleeping(self, request, context):
        return pb.IntResponse(value=alg.add_prone_sleeping(
            request.username, request.mac, request.ts, request.duration))

    def GetProneSleepingCount(self, request, context):
        return pb.IntResponse(value=alg.get_prone_sleeping_count(request.username))


def serve(host="0.0.0.0", port=50051, max_workers=10):
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=max_workers),
        interceptors=[_ExceptionInterceptor()],
    )
    pb_grpc.add_CalorieAlgServiceServicer_to_server(CalorieAlgServicer(), server)

    # 启用服务反射, 方便外部工具(如 grpcurl) 枚举服务与方法
    SERVICE_NAMES = (
        pb.DESCRIPTOR.services_by_name["CalorieAlgService"].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(SERVICE_NAMES, server)

    listen_addr = f"{host}:{port}"
    server.add_insecure_port(listen_addr)
    server.start()
    logger.info("CalorieAlg gRPC server started on %s (alg version: %s)",
                listen_addr, alg.get_version())
    logger.info("Server reflection enabled. Service: calorie_alg.CalorieAlgService")
    server.wait_for_termination()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Calorie Alg gRPC Server")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=50051, help="监听端口")
    parser.add_argument("--workers", type=int, default=10, help="工作线程数")
    args = parser.parse_args()
    serve(host=args.host, port=args.port, max_workers=args.workers)
