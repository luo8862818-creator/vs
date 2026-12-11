# -*- coding: utf-8 -*-
"""
底层ctypes极简封装，不做参数校验、不捕获/抛出业务异常
严格对齐PDF接口文档原生DLL导出函数名，修复函数注册缺失问题
"""
import ctypes
from ctypes import cdll, c_char_p, c_int, c_longlong, c_float, POINTER, byref
from typing import List
from .dll_config import DLL_PATH
from .dll_structs import SleepStageInfo, SleepInfo, CStatusInfo

# 类型别名
C_STR = c_char_p
C_INT = c_int
C_LL = c_longlong
C_FLOAT = c_float

class VSAlgorithmApi:
    def __init__(self, dll_path: str = None):
        # 默认使用 core/api/dll_config.py 中的全局绝对路径, 与 cwd 无关
        self.dll_path = dll_path or DLL_PATH
        self.dll = None
        self._missing_funcs = []
        self._initialize()

        # 业务实例保留（仅导入，不修改）
        from core.business import (
            SleepBusiness,
            TemperatureBusiness,
            StepsBusiness,
            CalorieBusiness,
            StatusBusiness,
            HumidityBusiness,
            IntensityBusiness,
            FatigueBusiness,
            PressureBusiness,
            RealtimeIntensityBusiness,
            ComfortLevelBusiness,
            ClothDetectionBusiness,
            StatusStatisticBusiness
        )
        self.use_sleep = SleepBusiness(self)
        self.use_temp = TemperatureBusiness(self)
        self.use_steps = StepsBusiness(self)
        self.use_calorie = CalorieBusiness(self)
        self.use_status = StatusBusiness(self)
        self.use_humi = HumidityBusiness(self)
        self.use_intensity = IntensityBusiness(self)
        self.use_fatigue = FatigueBusiness(self)
        self.use_pressure = PressureBusiness(self)
        self.use_realtime_intensity = RealtimeIntensityBusiness(self)
        self.use_comfort = ComfortLevelBusiness(self)
        self.use_cloth = ClothDetectionBusiness(self)
        self.use_status_statistic = StatusStatisticBusiness(self)

    def _initialize(self):
        self.dll = cdll.LoadLibrary(self.dll_path)
        self._register_all_funcs()
        if self._missing_funcs:
            print(f"缺失DLL函数: {self._missing_funcs}")

    def _register_func(self, dll, func_name, argtypes=None, restype=None):
        try:
            func = getattr(dll, func_name)
            if argtypes:
                func.argtypes = argtypes
            if restype:
                func.restype = restype
            return True
        except AttributeError:
            if func_name not in self._missing_funcs:
                self._missing_funcs.append(func_name)
            return False

    def _register_all_funcs(self):
        dll = self.dll
        # ===================== 1 基础实时获取 1.2.1 ~ 1.2.12 =====================
        self._register_func(dll, "vsCalorieGetVersionAPI", [], C_STR)
        self._register_func(dll, "vsCalorieInitAlgAPI", [C_STR], None)
        self._register_func(dll, "vsCalorieAddDataAPI", [C_STR,C_STR,C_LL,C_FLOAT,C_INT,C_INT,C_INT,C_INT,C_INT], None)
        self._register_func(dll, "vsCalorieGetTempAPI", [C_STR], C_FLOAT)
        self._register_func(dll, "vsCalorieGetCaloriesAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetStepsAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetStatusAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetHumiAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetIntensityAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetRealtimeIntensityAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetFatigueAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetPressureAPI", [C_STR], C_INT)

        # ===================== 2 指定时间实时数据 1.2.13 ~ 1.2.21 =====================
        self._register_func(dll, "vsCalorieGetTempByTsAPI", [C_STR,C_LL], C_FLOAT)
        self._register_func(dll, "vsCalorieGetCaloriesByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetStepsByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetStatusByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHumiByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetIntensityByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetFatigueByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetPressureByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetRealtimeIntensityByTsAPI", [C_STR,C_LL], C_INT)

        # ===================== 3 历史缓存数据 1.2.30 ~ 1.2.38 =====================
        self._register_func(dll, "vsCalorieGetHistoryTempByTsAPI", [C_STR,C_LL], C_FLOAT)
        self._register_func(dll, "vsCalorieGetHistoryCaloriesByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryStepsByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryStatusByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryHumiByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryIntensityByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryFatigueByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryPressureByTsAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieGetHistoryRealtimeIntensityByTsAPI", [C_STR,C_LL], C_INT)

        # ===================== 4 缓存写入 1.2.29 =====================
        self._register_func(dll, "vsCalorieAddHistoryDataAPI", [C_STR,C_STR,C_LL,C_FLOAT,C_INT,C_INT,C_INT,C_INT,C_INT], None)

        # ===================== 5 清理缓存 1.2.22 / 1.2.39 =====================
        self._register_func(dll, "vsCalorieClearDataAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsCalorieClearHistoryDataAPI", [C_STR,C_LL], C_INT)

        # ===================== 6 用户&衣服管理 1.2.23/24/26 =====================
        self._register_func(dll, "vsCalorieGetClothesNumAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieDeleteClothesAPI", [C_STR,C_STR], C_INT)
        self._register_func(dll, "vsCalorieGetAllUsernamesAPI", [], C_STR)

        # ===================== 7 参数配置 1.2.25 =====================
        self._register_func(dll, "vsCalorieSetParamsAPI", [C_INT,C_FLOAT], C_INT)

        # ===================== 8 舒适度 1.2.27 =====================
        self._register_func(dll, "vsCalorieHumiToComfortLevelAPI", [C_INT], C_INT)

        # ===================== 9 用户资料 1.2.28 修复入参5个(username,gender,age,height,weight) =====================
        self._register_func(dll, "vsCalorieSetUserInfoAPI", [C_STR,C_INT,C_INT,C_FLOAT,C_FLOAT], C_INT)

        # ===================== 10 通用睡眠 1.2.40~43 =====================
        self._register_func(dll, "vsCalorieInitSleepAlgAPI", [C_STR], None)
        self._register_func(dll, "vsCalorieAddSleepStageAPI", [C_STR,C_STR,C_LL,C_INT,C_INT,C_INT,C_FLOAT,C_INT,C_INT,C_INT], None)
        self._register_func(dll, "vsCalorieGetSleepInfoAPI", [C_STR,POINTER(SleepInfo)], C_INT)
        self._register_func(dll, "vsCalorieClearSleepAlgAPI", [C_STR], None)

        # ===================== 11 SC01一代标签睡眠 1.2.44~47 =====================
        self._register_func(dll, "vsCalorieInitSleepAlgForSC01API", [C_STR], None)
        self._register_func(dll, "vsCalorieAddSleepStageForSC01API", [C_STR,C_STR,C_LL,C_INT,C_FLOAT,C_INT,C_INT,C_INT], None)
        self._register_func(dll, "vsCalorieGetSleepInfoForSC01API", [C_STR,POINTER(SleepInfo)], C_INT)
        self._register_func(dll, "vsCalorieClearSleepAlgForSC01API", [C_STR], None)

        # ===================== 12 床垫睡眠 1.2.48~51 修复入参数量 =====================
        self._register_func(dll, "vsCalorieInitSleepAlgForMattressAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieAddSleepDataForMattressAPI", [C_STR,C_STR,C_LL,C_INT,C_INT,C_INT,C_INT,C_INT,C_INT,C_INT,C_INT,C_INT], C_INT)
        self._register_func(dll, "vsCalorieGetSleepInfoForMattressAPI", [C_STR,POINTER(SleepInfo)], C_INT)
        self._register_func(dll, "vsCalorieClearSleepAlgForMattressAPI", [C_STR], None)

        # ===================== 13 床垫独立数据 1.2.52~58 =====================
        self._register_func(dll, "vsMattressClearDataAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsMattressAddDataAPI", [C_STR,C_STR,C_LL,C_INT,C_INT,C_INT,C_INT,C_INT,C_INT], C_INT)
        self._register_func(dll, "vsMattressGetHeartRateAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsMattressGetRespRateAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsMattressGetSbpAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsMattressGetDbpAPI", [C_STR,C_LL], C_INT)
        self._register_func(dll, "vsMattressGetBpRiskAPI", [C_STR,C_LL], C_INT)

        # ===================== 14 睡醒事件 1.2.59 =====================
        self._register_func(dll, "vsGetWakeUpEventAPI", [C_STR], C_INT)

        # ===================== 15 状态统计 1.2.60~63 =====================
        self._register_func(dll, "vsCalorieInitStatusStatisticAlgAPI", [C_STR], C_INT)
        self._register_func(dll, "vsCalorieAddCacheDataForStatusStatisticAlgAPI", [C_STR, C_STR, C_LL, C_LL, C_INT, C_INT, C_FLOAT, C_INT, C_INT, C_INT], C_INT)
        self._register_func(dll, "vsCalorieGetStatusInfoAPI", [C_STR, POINTER(CStatusInfo)], C_INT)
        self._register_func(dll, "vsCalorieClearStatusStatisticAlgAPI", [C_STR], C_INT)

        # ===================== 16 新增接口 1.2.64~75 (PDF第5版) =====================
        # 1.2.64 获取使用中的衣服
        self._register_func(dll, "vsCalorieGetUsedClothesAPI", [C_STR, C_LL], C_STR)
        # 1.2.65 获取指定时间的床垫状态
        self._register_func(dll, "vsMattressGetStatusAPI", [C_STR, C_LL], C_INT)
        # 1.2.66~69 跌倒检测
        self._register_func(dll, "vsInitFallCheckAlgAPI", [C_STR], C_INT)
        self._register_func(dll, "vsAddSleepStageForFallCheckAlgAPI", [C_STR, C_LL, C_INT], C_INT)
        self._register_func(dll, "vsFallCheckAlgAPI", [C_STR, C_LL, C_INT], C_INT)
        self._register_func(dll, "vsClearFallCheckAlgAPI", [C_STR], C_INT)
        # 1.2.70 融合睡眠信息
        self._register_func(dll, "vsGetFusedSleepInfoAPI", [C_STR, POINTER(SleepInfo)], C_INT)
        # 1.2.71~73 用户设置
        self._register_func(dll, "vsCalorieSetTimeZoneAPI", [C_STR, C_FLOAT], C_INT)
        self._register_func(dll, "vsCalorieSetSyncTimeAPI", [C_STR, POINTER(C_LL), C_INT], C_INT)
        self._register_func(dll, "vsCalorieSetUserTypeAPI", [C_STR, C_INT], C_INT)
        # 1.2.74~75 俯卧睡眠
        self._register_func(dll, "vsCalorieAddProneSleepingAPI", [C_STR, C_STR, C_LL, C_INT], C_INT)
        self._register_func(dll, "vsCalorieGetProneSleepingCountAPI", [C_STR], C_INT)

        # ===================== 17 床垫 HRV/睡眠阶段 实时+历史接口 V1.2.37 (SOBM-188/189) =====================
        # 实时通道(床垫在线BCG嵌入式广播数据)
        self._register_func(dll, "vsMattressAddHrvAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT], C_INT)
        self._register_func(dll, "vsMattressAddSleepStageAPI", [C_STR, C_STR, C_LL, C_INT], C_INT)
        self._register_func(dll, "vsMattressGetHrvAPI", [C_STR, C_LL], C_FLOAT)
        self._register_func(dll, "vsMattressGetHrvQualityAPI", [C_STR, C_LL], C_INT)
        self._register_func(dll, "vsMattressGetSleepStageAPI", [C_STR, C_LL], C_INT)
        # 历史通道(离线批量数据, 与实时缓存相互独立)
        self._register_func(dll, "vsMattressAddHistoryHrvAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT], C_INT)
        self._register_func(dll, "vsMattressAddHistorySleepStageAPI", [C_STR, C_STR, C_LL, C_INT], C_INT)
        self._register_func(dll, "vsMattressGetHistoryHrvAPI", [C_STR, C_LL], C_FLOAT)
        self._register_func(dll, "vsMattressGetHistoryHrvQualityAPI", [C_STR, C_LL], C_INT)
        self._register_func(dll, "vsMattressGetHistorySleepStageAPI", [C_STR, C_LL], C_INT)
        # 配套: 清除床垫历史缓存
        self._register_func(dll, "vsMattressClearHistoryDataAPI", [C_STR, C_LL], C_INT)

    # 基础字符串转换，仅做编码，无校验抛错
    def _to_cstr(self, s: str):
        return s.encode("utf-8") if s else None

    def _from_cstr(self, cstr):
        return cstr.decode("utf-8") if cstr else ""

    # ==================== 基础实时获取接口 ====================
    def vsCalorieGetVersionAPI(self) -> str:
        return self._from_cstr(self.dll.vsCalorieGetVersionAPI())

    def vsCalorieInitAlgAPI(self, username: str):
        self.dll.vsCalorieInitAlgAPI(self._to_cstr(username))

    def vsCalorieAddDataAPI(self, username: str, mac: str, ts: int, temp: float, humi: int, status: int, steps: int, intensity: int, realtime_intensity: int):
        self.dll.vsCalorieAddDataAPI(
            self._to_cstr(username), self._to_cstr(mac),
            ts, temp, humi, status, steps, intensity, realtime_intensity
        )

    def vsCalorieGetTempAPI(self, username: str) -> float:
        return self.dll.vsCalorieGetTempAPI(self._to_cstr(username))

    def vsCalorieGetCaloriesAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetCaloriesAPI(self._to_cstr(username))

    def vsCalorieGetStepsAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetStepsAPI(self._to_cstr(username))

    def vsCalorieGetStatusAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetStatusAPI(self._to_cstr(username))

    def vsCalorieGetHumiAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetHumiAPI(self._to_cstr(username))

    def vsCalorieGetIntensityAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetIntensityAPI(self._to_cstr(username))

    def vsCalorieGetRealtimeIntensityAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetRealtimeIntensityAPI(self._to_cstr(username))

    def vsCalorieGetFatigueAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetFatigueAPI(self._to_cstr(username))

    def vsCalorieGetPressureAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetPressureAPI(self._to_cstr(username))

    # ==================== 指定时间实时数据 ====================
    def vsCalorieGetTempByTsAPI(self, username: str, ts: int) -> float:
        return self.dll.vsCalorieGetTempByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetCaloriesByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetCaloriesByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetStepsByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetStepsByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetStatusByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetStatusByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHumiByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHumiByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetIntensityByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetIntensityByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetFatigueByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetFatigueByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetPressureByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetPressureByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetRealtimeIntensityByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetRealtimeIntensityByTsAPI(self._to_cstr(username), ts)

    # ==================== 历史缓存查询 ====================
    def vsCalorieGetHistoryTempByTsAPI(self, username: str, ts: int) -> float:
        return self.dll.vsCalorieGetHistoryTempByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryCaloriesByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryCaloriesByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryStepsByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryStepsByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryStatusByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryStatusByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryHumiByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryHumiByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryIntensityByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryIntensityByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryFatigueByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryFatigueByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryPressureByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryPressureByTsAPI(self._to_cstr(username), ts)

    def vsCalorieGetHistoryRealtimeIntensityByTsAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieGetHistoryRealtimeIntensityByTsAPI(self._to_cstr(username), ts)

    # ==================== 写入历史缓存 ====================
    def vsCalorieAddHistoryDataAPI(self, username: str, mac: str, ts: int, temp: float, humi: int, status: int, steps: int, intensity: int, realtime_intensity: int):
        self.dll.vsCalorieAddHistoryDataAPI(
            self._to_cstr(username), self._to_cstr(mac),
            ts, temp, humi, status, steps, intensity, realtime_intensity
        )

    # ==================== 清理缓存 ====================
    def vsCalorieClearDataAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieClearDataAPI(self._to_cstr(username), ts)

    def vsCalorieClearHistoryDataAPI(self, username: str, ts: int) -> int:
        return self.dll.vsCalorieClearHistoryDataAPI(self._to_cstr(username), ts)

    # ==================== 用户衣服管理 ====================
    def vsCalorieGetClothesNumAPI(self, username: str) -> int:
        return self.dll.vsCalorieGetClothesNumAPI(self._to_cstr(username))

    def vsCalorieDeleteClothesAPI(self, username: str, mac: str) -> int:
        return self.dll.vsCalorieDeleteClothesAPI(self._to_cstr(username), self._to_cstr(mac))

    def vsCalorieGetAllUsernamesAPI(self) -> List[str]:
        raw = self._from_cstr(self.dll.vsCalorieGetAllUsernamesAPI())
        return raw.split() if raw else []

    # ==================== 参数配置 ====================
    def vsCalorieSetParamsAPI(self, code: int, value: float) -> int:
        return self.dll.vsCalorieSetParamsAPI(code, value)

    # ==================== 舒适度转换 ====================
    def vsCalorieHumiToComfortLevelAPI(self, humi: int) -> int:
        return self.dll.vsCalorieHumiToComfortLevelAPI(humi)

    # ==================== 用户资料 修复5个入参 ====================
    def vsCalorieSetUserInfoAPI(self, username: str, gender: int, age: int, height: float, weight: float) -> int:
        return self.dll.vsCalorieSetUserInfoAPI(self._to_cstr(username), gender, age, height, weight)

    # ==================== 通用睡眠 ====================
    def vsCalorieInitSleepAlgAPI(self, username: str):
        self.dll.vsCalorieInitSleepAlgAPI(self._to_cstr(username))

    def vsCalorieAddSleepStageAPI(self, username: str, mac: str, st: int, duration: int, stage: int, turn_over_num: int, temp: float, steps: int, awake_num: int, body_move_num: int):
        self.dll.vsCalorieAddSleepStageAPI(
            self._to_cstr(username), self._to_cstr(mac),
            st, duration, stage, turn_over_num, temp, steps, awake_num, body_move_num
        )

    def vsCalorieGetSleepInfoAPI(self, username: str) -> SleepInfo:
        info = SleepInfo()
        self.dll.vsCalorieGetSleepInfoAPI(self._to_cstr(username), byref(info))
        return info

    def vsCalorieClearSleepAlgAPI(self, username: str):
        self.dll.vsCalorieClearSleepAlgAPI(self._to_cstr(username))

    # ==================== SC01一代标签睡眠 ====================
    def vsCalorieInitSleepAlgForSC01API(self, username: str):
        self.dll.vsCalorieInitSleepAlgForSC01API(self._to_cstr(username))

    def vsCalorieAddSleepStageForSC01API(self, username: str, mac: str, st: int, duration: int, temp: float, humi: int, steps: int, strength: int):
        self.dll.vsCalorieAddSleepStageForSC01API(
            self._to_cstr(username), self._to_cstr(mac),
            st, duration, temp, humi, steps, strength
        )

    def vsCalorieGetSleepInfoForSC01API(self, username: str) -> SleepInfo:
        info = SleepInfo()
        self.dll.vsCalorieGetSleepInfoForSC01API(self._to_cstr(username), byref(info))
        return info

    def vsCalorieClearSleepAlgForSC01API(self, username: str):
        self.dll.vsCalorieClearSleepAlgForSC01API(self._to_cstr(username))

    # ==================== 床垫睡眠 ====================
    def vsCalorieInitSleepAlgForMattressAPI(self, username: str) -> int:
        return self.dll.vsCalorieInitSleepAlgForMattressAPI(self._to_cstr(username))

    def vsCalorieAddSleepDataForMattressAPI(self, username: str, mac: str, st: int, duration: int, hr: int, resp: int, status: int, quality: int, quiet_percent: int, body_move_percent: int, p1: int, p2: int) -> int:
        return self.dll.vsCalorieAddSleepDataForMattressAPI(
            self._to_cstr(username), self._to_cstr(mac),
            st, duration, hr, resp, status, quality, quiet_percent, body_move_percent, p1, p2
        )

    def vsCalorieGetSleepInfoForMattressAPI(self, username: str) -> SleepInfo:
        info = SleepInfo()
        self.dll.vsCalorieGetSleepInfoForMattressAPI(self._to_cstr(username), byref(info))
        return info

    def vsCalorieClearSleepAlgForMattressAPI(self, username: str):
        self.dll.vsCalorieClearSleepAlgForMattressAPI(self._to_cstr(username))

    # ==================== 床垫独立数据 ====================
    def vsMattressClearDataAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressClearDataAPI(self._to_cstr(username), ts)

    def vsMattressAddDataAPI(self, username: str, mac: str, ts: int, hr: int, resp: int, status: int, quality: int, sbp: int, dbp: int) -> int:
        return self.dll.vsMattressAddDataAPI(
            self._to_cstr(username), self._to_cstr(mac),
            ts, hr, resp, status, quality, sbp, dbp
        )

    def vsMattressGetHeartRateAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressGetHeartRateAPI(self._to_cstr(username), ts)

    def vsMattressGetRespRateAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressGetRespRateAPI(self._to_cstr(username), ts)

    def vsMattressGetSbpAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressGetSbpAPI(self._to_cstr(username), ts)

    def vsMattressGetDbpAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressGetDbpAPI(self._to_cstr(username), ts)

    def vsMattressGetBpRiskAPI(self, username: str, ts: int) -> int:
        return self.dll.vsMattressGetBpRiskAPI(self._to_cstr(username), ts)

    # ==================== 睡醒事件 ====================
    def vsGetWakeUpEventAPI(self, username: str) -> int:
        return self.dll.vsGetWakeUpEventAPI(self._to_cstr(username))

    # ==================== 状态统计 ====================
    def vsCalorieInitStatusStatisticAlgAPI(self, username: str) -> int:
        """初始化状态统计算法"""
        return self.dll.vsCalorieInitStatusStatisticAlgAPI(self._to_cstr(username))

    def vsCalorieAddCacheDataForStatusStatisticAlgAPI(self, username: str, mac: str, st: int, ed: int, stage: int, turn_over_num: int, temp: float, steps: int, awake_num: int, body_move_num: int) -> int:
        """为状态统计算法添加数据"""
        return self.dll.vsCalorieAddCacheDataForStatusStatisticAlgAPI(
            self._to_cstr(username), self._to_cstr(mac),
            st, ed, stage, turn_over_num, temp, steps, awake_num, body_move_num
        )

    def vsCalorieGetStatusInfoAPI(self, username: str) -> List[CStatusInfo]:
        """获取状态统计结果（传入固定大小数组，DLL 填充数据并返回段数）"""
        info_arr = (CStatusInfo * 200)()
        num = self.dll.vsCalorieGetStatusInfoAPI(self._to_cstr(username), info_arr)
        if num <= 0:
            return []
        return [info_arr[i] for i in range(num)]

    def vsCalorieClearStatusStatisticAlgAPI(self, username: str) -> int:
        """清理状态统计算法（0表示清理成功，<0是错误码）"""
        return self.dll.vsCalorieClearStatusStatisticAlgAPI(self._to_cstr(username))

    # ==================== 新增接口 1.2.64~75 (PDF第5版) ====================
    def vsCalorieGetUsedClothesAPI(self, username: str, ts: int) -> str:
        """获取指定时间用户正在使用的衣服MAC地址(1.2.64)"""
        return self._from_cstr(self.dll.vsCalorieGetUsedClothesAPI(self._to_cstr(username), ts))

    def vsMattressGetStatusAPI(self, username: str, ts: int) -> int:
        """获取指定时间的床垫状态，<0表示无效值(1.2.65)"""
        return self.dll.vsMattressGetStatusAPI(self._to_cstr(username), ts)

    def vsInitFallCheckAlgAPI(self, username: str) -> int:
        """初始化跌倒检测算法(1.2.66)，0成功，<0失败"""
        return self.dll.vsInitFallCheckAlgAPI(self._to_cstr(username))

    def vsAddSleepStageForFallCheckAlgAPI(self, username: str, ts: int, stage: int) -> int:
        """向跌倒检测算法添加睡眠阶段数据(1.2.67)，0成功，<0失败"""
        return self.dll.vsAddSleepStageForFallCheckAlgAPI(self._to_cstr(username), ts, stage)

    def vsFallCheckAlgAPI(self, username: str, ts: int, status: int) -> int:
        """跌倒检测(1.2.68)，0未跌倒，1跌倒，<0错误"""
        return self.dll.vsFallCheckAlgAPI(self._to_cstr(username), ts, status)

    def vsClearFallCheckAlgAPI(self, username: str) -> int:
        """清除跌倒检测算法缓存(1.2.69)，0成功，<0失败"""
        return self.dll.vsClearFallCheckAlgAPI(self._to_cstr(username))

    def vsGetFusedSleepInfoAPI(self, username: str) -> SleepInfo:
        """获取融合后的睡眠综合信息(1.2.70)"""
        info = SleepInfo()
        self.dll.vsGetFusedSleepInfoAPI(self._to_cstr(username), byref(info))
        return info

    def vsCalorieSetTimeZoneAPI(self, username: str, tz: float) -> int:
        """设置用户所在时区(1.2.71)，如东八区传8.0，0成功，<0失败"""
        return self.dll.vsCalorieSetTimeZoneAPI(self._to_cstr(username), tz)

    def vsCalorieSetSyncTimeAPI(self, username: str, ts_list) -> int:
        """设置用户同步操作的时间点(1.2.72)，ts_list为毫秒时间戳列表，0成功，<0失败"""
        size = len(ts_list)
        ts_arr = (C_LL * size)(*ts_list)
        return self.dll.vsCalorieSetSyncTimeAPI(self._to_cstr(username), ts_arr, size)

    def vsCalorieSetUserTypeAPI(self, username: str, user_type: int) -> int:
        """设置用户类型(1.2.73)，0成功，<0失败"""
        return self.dll.vsCalorieSetUserTypeAPI(self._to_cstr(username), user_type)

    def vsCalorieAddProneSleepingAPI(self, username: str, mac: str, ts: int, duration: int) -> int:
        """添加俯卧睡眠数据(1.2.74)，duration单位秒，0成功，<0失败"""
        return self.dll.vsCalorieAddProneSleepingAPI(
            self._to_cstr(username), self._to_cstr(mac), ts, duration
        )

    def vsCalorieGetProneSleepingCountAPI(self, username: str) -> int:
        """获取用户俯卧睡眠次数(1.2.75)，<0表示错误"""
        return self.dll.vsCalorieGetProneSleepingCountAPI(self._to_cstr(username))

    # ==================== 床垫 HRV/睡眠阶段 实时通道 V1.2.37 (SOBM-188/189) ====================
    def vsMattressAddHrvAPI(self, username: str, mac: str, ts: int, hrv: float, quality: int) -> int:
        """写入一条实时HRV(SDNN, ms)及其质量等级(SOBM-188)
        HRV有效范围[3,200], 越界返回-255且不写入缓存; 0=成功, <0=错误码"""
        return self.dll.vsMattressAddHrvAPI(
            self._to_cstr(username), self._to_cstr(mac), ts, hrv, quality
        )

    def vsMattressAddSleepStageAPI(self, username: str, mac: str, ts: int, stage: int) -> int:
        """写入一条实时睡眠阶段(SOBM-189); stage: 0=清醒 1=REM 2=浅睡 3=深睡"""
        return self.dll.vsMattressAddSleepStageAPI(
            self._to_cstr(username), self._to_cstr(mac), ts, stage
        )

    def vsMattressGetHrvAPI(self, username: str, ts: int) -> float:
        """返回ts时刻(或之前最近)的实时HRV; 无数据返回-1.0"""
        return self.dll.vsMattressGetHrvAPI(self._to_cstr(username), ts)

    def vsMattressGetHrvQualityAPI(self, username: str, ts: int) -> int:
        """返回ts时刻(或之前最近)的实时HRV质量等级; 无数据返回-1"""
        return self.dll.vsMattressGetHrvQualityAPI(self._to_cstr(username), ts)

    def vsMattressGetSleepStageAPI(self, username: str, ts: int) -> int:
        """返回ts时刻(或之前最近)的实时睡眠阶段; 无数据返回-1"""
        return self.dll.vsMattressGetSleepStageAPI(self._to_cstr(username), ts)

    # ==================== 床垫 HRV/睡眠阶段 历史通道 V1.2.37 ====================
    def vsMattressAddHistoryHrvAPI(self, username: str, mac: str, ts: int, hrv: float, quality: int) -> int:
        """写入一条历史HRV(SDNN, ms)及其质量等级; HRV有效范围[3,200], 越界返回-255"""
        return self.dll.vsMattressAddHistoryHrvAPI(
            self._to_cstr(username), self._to_cstr(mac), ts, hrv, quality
        )

    def vsMattressAddHistorySleepStageAPI(self, username: str, mac: str, ts: int, stage: int) -> int:
        """写入一条历史睡眠阶段; stage: 0=清醒 1=REM 2=浅睡 3=深睡"""
        return self.dll.vsMattressAddHistorySleepStageAPI(
            self._to_cstr(username), self._to_cstr(mac), ts, stage
        )

    def vsMattressGetHistoryHrvAPI(self, username: str, ts: int) -> float:
        """返回ts时刻(或之前最近)的历史HRV; 无数据返回-1.0"""
        return self.dll.vsMattressGetHistoryHrvAPI(self._to_cstr(username), ts)

    def vsMattressGetHistoryHrvQualityAPI(self, username: str, ts: int) -> int:
        """返回ts时刻(或之前最近)的历史HRV质量等级; 无数据返回-1"""
        return self.dll.vsMattressGetHistoryHrvQualityAPI(self._to_cstr(username), ts)

    def vsMattressGetHistorySleepStageAPI(self, username: str, ts: int) -> int:
        """返回ts时刻(或之前最近)的历史睡眠阶段; 无数据返回-1"""
        return self.dll.vsMattressGetHistorySleepStageAPI(self._to_cstr(username), ts)

    def vsMattressClearHistoryDataAPI(self, username: str, ts: int) -> int:
        """清除床垫历史缓存(HRV/睡眠阶段/心率/呼吸/血压等), 0=成功"""
        return self.dll.vsMattressClearHistoryDataAPI(self._to_cstr(username), ts)