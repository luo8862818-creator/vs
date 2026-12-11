"""
calorie_alg_wrapper.py
使用 ctypes 封装 calorie 算法库(DLL/SO), 供 Python 调用。
自动识别平台加载对应架构的算法库。
"""
import os
import sys
import ctypes
import threading
from ctypes import c_int, c_longlong, c_float, c_char_p, c_void_p, POINTER, Structure, Array


# 算法库内部虽有互斥锁, 但偶发内存访问违规仍可能出现。
# 此处在 Python 层再加一层全局锁作为防御, 降低并发触发概率。
_lib_lock = threading.Lock()


def _synchronized(func):
    """装饰器: 串行化对算法库的调用。"""
    def wrapper(*args, **kwargs):
        with _lib_lock:
            return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper




# ---------------------------------------------------------------------------
# 结构体定义 (与 C 头文件 calorie_alg_api_for_python.h 对齐)
# ---------------------------------------------------------------------------
class SleepStageInfo(Structure):
    """对应 C++ SleepStageInfo (data_structure.h), 字段顺序与对齐须严格一致。

    C++ 布局 (64位, 默认对齐):
      stage(int) @0, padding @4, start_ts(ll) @8, stop_ts(ll) @16,
      turn_over_num(int) @24, temp(float) @28, steps(int) @32,
      awake_num(int) @36, body_move_num(int) @40, padding @44
      总大小 = 48 字节 (8 字节对齐)
    """
    _fields_ = [
        ("stage", c_int),
        ("_pad0", c_int),            # 对齐填充: stage 后补 4 字节使 start_ts 按 8 字节对齐
        ("start_ts", c_longlong),
        ("stop_ts", c_longlong),
        ("turn_over_num", c_int),
        ("temp", c_float),
        ("steps", c_int),
        ("awake_num", c_int),
        ("body_move_num", c_int),
        ("_pad1", c_int),            # 尾部填充: 使结构体大小为 8 的倍数 (48 字节)
    ]


class CSleepInfo(Structure):
    """对应 C CSleepInfo, sleep_stage_list 为定长 500。"""
    _fields_ = [
        ("score", c_int),
        ("sleep_ts", c_longlong),
        ("awake_ts", c_longlong),
        ("sleep_duration", c_int),
        ("awake_count", c_int),
        ("awake_percent", c_float),
        ("rem_percent", c_float),
        ("light_percent", c_float),
        ("deep_percent", c_float),
        ("awake_duration", c_int),
        ("rem_duration", c_int),
        ("light_duration", c_int),
        ("deep_duration", c_int),
        ("turn_over_num", c_int),
        ("body_movement_num", c_int),
        ("sleep_stage_list", SleepStageInfo * 500),
        ("sleep_stage_num", c_int),
    ]


class CStatusInfo(Structure):
    """对应 C CStatusInfo。"""
    _fields_ = [
        ("st", c_longlong),
        ("ed", c_longlong),
        ("status", c_int),
    ]


# ---------------------------------------------------------------------------
# 库加载
# ---------------------------------------------------------------------------
def _get_lib_dir():
    """根据当前平台返回算法库所在目录。"""
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alg", "libs")
    if sys.platform.startswith("win"):
        return os.path.join(base, "win")
    elif sys.platform.startswith("linux"):
        machine = os.uname().machine
        if machine in ("aarch64", "arm64"):
            return os.path.join(base, "linux_aarch64")
        return os.path.join(base, "linux_x86_64")
    raise RuntimeError(f"不支持的平台: {sys.platform}")


def _find_lib(lib_dir):
    """在目录中查找算法库文件。"""
    ext = ".dll" if sys.platform.startswith("win") else ".so"
    candidates = [f for f in os.listdir(lib_dir) if f.endswith(ext)]
    if not candidates:
        raise RuntimeError(f"在 {lib_dir} 中未找到算法库文件")
    # 优先取名字里含 "python" 的库
    candidates.sort(key=lambda f: (0 if "python" in f else 1, f))
    return os.path.join(lib_dir, candidates[0])


_lib_path = _find_lib(_get_lib_dir())
_lib = ctypes.CDLL(_lib_path)


# ---------------------------------------------------------------------------
# 函数签名声明
# ---------------------------------------------------------------------------
# 基础接口
_lib.vsCalorieInitAlgAPI.argtypes = [c_char_p]
_lib.vsCalorieInitAlgAPI.restype = c_int

_lib.vsCalorieGetVersionAPI.argtypes = []
_lib.vsCalorieGetVersionAPI.restype = c_char_p

_lib.vsCalorieAddDataAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_float, c_int, c_int, c_int, c_int, c_int]
_lib.vsCalorieAddDataAPI.restype = None

_lib.vsCalorieGetCaloriesAPI.argtypes = [c_char_p]
_lib.vsCalorieGetCaloriesAPI.restype = c_int

_lib.vsCalorieGetStepsAPI.argtypes = [c_char_p]
_lib.vsCalorieGetStepsAPI.restype = c_int

_lib.vsCalorieGetStatusAPI.argtypes = [c_char_p]
_lib.vsCalorieGetStatusAPI.restype = c_int

_lib.vsCalorieGetHumiAPI.argtypes = [c_char_p]
_lib.vsCalorieGetHumiAPI.restype = c_int

_lib.vsCalorieGetTempAPI.argtypes = [c_char_p]
_lib.vsCalorieGetTempAPI.restype = c_float

_lib.vsCalorieGetIntensityAPI.argtypes = [c_char_p]
_lib.vsCalorieGetIntensityAPI.restype = c_int

_lib.vsCalorieGetRealtimeIntensityAPI.argtypes = [c_char_p]
_lib.vsCalorieGetRealtimeIntensityAPI.restype = c_int

_lib.vsCalorieGetFatigueAPI.argtypes = [c_char_p]
_lib.vsCalorieGetFatigueAPI.restype = c_int

_lib.vsCalorieGetPressureAPI.argtypes = [c_char_p]
_lib.vsCalorieGetPressureAPI.restype = c_int

# 按时间戳获取
_lib.vsCalorieGetCaloriesByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetCaloriesByTsAPI.restype = c_int

_lib.vsCalorieGetStepsByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetStepsByTsAPI.restype = c_int

_lib.vsCalorieGetStatusByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetStatusByTsAPI.restype = c_int

_lib.vsCalorieGetHumiByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHumiByTsAPI.restype = c_int

_lib.vsCalorieGetTempByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetTempByTsAPI.restype = c_float

_lib.vsCalorieGetIntensityByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetIntensityByTsAPI.restype = c_int

_lib.vsCalorieGetRealtimeIntensityByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetRealtimeIntensityByTsAPI.restype = c_int

_lib.vsCalorieGetFatigueByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetFatigueByTsAPI.restype = c_int

_lib.vsCalorieGetPressureByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetPressureByTsAPI.restype = c_int

_lib.vsCalorieClearDataAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieClearDataAPI.restype = c_int

_lib.vsCalorieGetUsedClothesAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetUsedClothesAPI.restype = c_char_p

# 历史数据接口
_lib.vsCalorieAddHistoryDataAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_float, c_int, c_int, c_int, c_int, c_int]
_lib.vsCalorieAddHistoryDataAPI.restype = None

_lib.vsCalorieGetHistoryCaloriesByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryCaloriesByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryStepsByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryStepsByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryStatusByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryStatusByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryHumiByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryHumiByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryTempByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryTempByTsAPI.restype = c_float

_lib.vsCalorieGetHistoryIntensityByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryIntensityByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryRealtimeIntensityByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryRealtimeIntensityByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryFatigueByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryFatigueByTsAPI.restype = c_int

_lib.vsCalorieGetHistoryPressureByTsAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieGetHistoryPressureByTsAPI.restype = c_int

_lib.vsCalorieClearHistoryDataAPI.argtypes = [c_char_p, c_longlong]
_lib.vsCalorieClearHistoryDataAPI.restype = c_int

_lib.vsCalorieGetClothesNumAPI.argtypes = [c_char_p]
_lib.vsCalorieGetClothesNumAPI.restype = c_int

_lib.vsCalorieDeleteClothesAPI.argtypes = [c_char_p, c_char_p]
_lib.vsCalorieDeleteClothesAPI.restype = c_int

_lib.vsCalorieGetAllUsernamesAPI.argtypes = []
_lib.vsCalorieGetAllUsernamesAPI.restype = c_char_p

_lib.vsCalorieSetParamsAPI.argtypes = [c_int, c_float]
_lib.vsCalorieSetParamsAPI.restype = c_int

_lib.vsCalorieHumiToComfortLevelAPI.argtypes = [c_int]
_lib.vsCalorieHumiToComfortLevelAPI.restype = c_int

_lib.vsCalorieSetUserInfoAPI.argtypes = [c_char_p, c_int, c_int, c_float, c_float]
_lib.vsCalorieSetUserInfoAPI.restype = c_int

# 睡眠算法
_lib.vsCalorieInitSleepAlgAPI.argtypes = [c_char_p]
_lib.vsCalorieInitSleepAlgAPI.restype = c_int

_lib.vsCalorieAddSleepStageAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int, c_int, c_int, c_float, c_int, c_int, c_int]
_lib.vsCalorieAddSleepStageAPI.restype = c_int

_lib.vsCalorieGetSleepInfoAPI.argtypes = [c_char_p, POINTER(CSleepInfo)]
_lib.vsCalorieGetSleepInfoAPI.restype = c_int

_lib.vsCalorieClearSleepAlgAPI.argtypes = [c_char_p]
_lib.vsCalorieClearSleepAlgAPI.restype = c_int

# 睡眠算法 For SC01
_lib.vsCalorieInitSleepAlgForSC01API.argtypes = [c_char_p]
_lib.vsCalorieInitSleepAlgForSC01API.restype = c_int

_lib.vsCalorieAddSleepStageForSC01API.argtypes = [c_char_p, c_char_p, c_longlong, c_int, c_float, c_int, c_int, c_int]
_lib.vsCalorieAddSleepStageForSC01API.restype = c_int

_lib.vsCalorieGetSleepInfoForSC01API.argtypes = [c_char_p, POINTER(CSleepInfo)]
_lib.vsCalorieGetSleepInfoForSC01API.restype = c_int

_lib.vsCalorieClearSleepAlgForSC01API.argtypes = [c_char_p]
_lib.vsCalorieClearSleepAlgForSC01API.restype = c_int

# 跌倒二次修正算法
_lib.vsInitFallCheckAlgAPI.argtypes = [c_char_p]
_lib.vsInitFallCheckAlgAPI.restype = c_int

_lib.vsAddSleepStageForFallCheckAlgAPI.argtypes = [c_char_p, c_longlong, c_int]
_lib.vsAddSleepStageForFallCheckAlgAPI.restype = c_int

_lib.vsFallCheckAlgAPI.argtypes = [c_char_p, c_longlong, c_int]
_lib.vsFallCheckAlgAPI.restype = c_int

_lib.vsClearFallCheckAlgAPI.argtypes = [c_char_p]
_lib.vsClearFallCheckAlgAPI.restype = c_int

# 智能床垫 - 睡眠
_lib.vsCalorieInitSleepAlgForMattressAPI.argtypes = [c_char_p]
_lib.vsCalorieInitSleepAlgForMattressAPI.restype = c_int

_lib.vsCalorieAddSleepDataForMattressAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int, c_int, c_int, c_int, c_int, c_int, c_int, c_int, c_int]
_lib.vsCalorieAddSleepDataForMattressAPI.restype = c_int

_lib.vsCalorieGetSleepInfoForMattressAPI.argtypes = [c_char_p, POINTER(CSleepInfo)]
_lib.vsCalorieGetSleepInfoForMattressAPI.restype = c_int

_lib.vsCalorieClearSleepAlgForMattressAPI.argtypes = [c_char_p]
_lib.vsCalorieClearSleepAlgForMattressAPI.restype = c_int

_lib.vsGetFusedSleepInfoAPI.argtypes = [c_char_p, POINTER(CSleepInfo)]
_lib.vsGetFusedSleepInfoAPI.restype = c_int

# 床垫数据
_lib.vsMattressClearDataAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressClearDataAPI.restype = c_int

_lib.vsMattressAddDataAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int, c_int, c_int, c_int, c_int, c_int]
_lib.vsMattressAddDataAPI.restype = c_int

_lib.vsMattressAddHrvAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_float, c_int]
_lib.vsMattressAddHrvAPI.restype = c_int

_lib.vsMattressAddSleepStageAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int]
_lib.vsMattressAddSleepStageAPI.restype = c_int

_lib.vsMattressGetHrvAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHrvAPI.restype = c_float

_lib.vsMattressGetHrvQualityAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHrvQualityAPI.restype = c_int

_lib.vsMattressGetSleepStageAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetSleepStageAPI.restype = c_int

_lib.vsMattressGetHeartRateAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHeartRateAPI.restype = c_int

_lib.vsMattressGetRespRateAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetRespRateAPI.restype = c_int

_lib.vsMattressGetSbpAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetSbpAPI.restype = c_int

_lib.vsMattressGetDbpAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetDbpAPI.restype = c_int

_lib.vsMattressGetStatusAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetStatusAPI.restype = c_int

_lib.vsMattressGetBpRiskAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetBpRiskAPI.restype = c_int

# 床垫历史数据
_lib.vsMattressClearHistoryDataAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressClearHistoryDataAPI.restype = c_int

_lib.vsMattressAddHistoryDataAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int, c_int, c_int, c_int, c_int, c_int]
_lib.vsMattressAddHistoryDataAPI.restype = c_int

_lib.vsMattressAddHistoryHrvAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_float, c_int]
_lib.vsMattressAddHistoryHrvAPI.restype = c_int

_lib.vsMattressAddHistorySleepStageAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int]
_lib.vsMattressAddHistorySleepStageAPI.restype = c_int

_lib.vsMattressGetHistoryHrvAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryHrvAPI.restype = c_float

_lib.vsMattressGetHistoryHrvQualityAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryHrvQualityAPI.restype = c_int

_lib.vsMattressGetHistorySleepStageAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistorySleepStageAPI.restype = c_int

_lib.vsMattressGetHistoryHeartRateAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryHeartRateAPI.restype = c_int

_lib.vsMattressGetHistoryRespRateAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryRespRateAPI.restype = c_int

_lib.vsMattressGetHistorySbpAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistorySbpAPI.restype = c_int

_lib.vsMattressGetHistoryDbpAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryDbpAPI.restype = c_int

_lib.vsMattressGetHistoryStatusAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryStatusAPI.restype = c_int

_lib.vsMattressGetHistoryBpRiskAPI.argtypes = [c_char_p, c_longlong]
_lib.vsMattressGetHistoryBpRiskAPI.restype = c_int

_lib.vsGetWakeUpEventAPI.argtypes = [c_char_p]
_lib.vsGetWakeUpEventAPI.restype = c_int

# 状态统计算法
_lib.vsCalorieInitStatusStatisticAlgAPI.argtypes = [c_char_p]
_lib.vsCalorieInitStatusStatisticAlgAPI.restype = c_int

_lib.vsCalorieAddCacheDataForStatusStatisticAlgAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_longlong, c_int, c_int, c_float, c_int, c_int, c_int]
_lib.vsCalorieAddCacheDataForStatusStatisticAlgAPI.restype = c_int

_lib.vsCalorieGetStatusInfoAPI.argtypes = [c_char_p, POINTER(CStatusInfo)]
_lib.vsCalorieGetStatusInfoAPI.restype = c_int

_lib.vsCalorieClearStatusStatisticAlgAPI.argtypes = [c_char_p]
_lib.vsCalorieClearStatusStatisticAlgAPI.restype = c_int

# 其他设置
_lib.vsCalorieSetTimeZoneAPI.argtypes = [c_char_p, c_float]
_lib.vsCalorieSetTimeZoneAPI.restype = c_int

_lib.vsCalorieSetSyncTimeAPI.argtypes = [c_char_p, POINTER(c_longlong), c_int]
_lib.vsCalorieSetSyncTimeAPI.restype = c_int

_lib.vsCalorieSetUserTypeAPI.argtypes = [c_char_p, c_int]
_lib.vsCalorieSetUserTypeAPI.restype = c_int

_lib.vsCalorieAddProneSleepingAPI.argtypes = [c_char_p, c_char_p, c_longlong, c_int]
_lib.vsCalorieAddProneSleepingAPI.restype = c_int

_lib.vsCalorieGetProneSleepingCountAPI.argtypes = [c_char_p]
_lib.vsCalorieGetProneSleepingCountAPI.restype = c_int


# ---------------------------------------------------------------------------
# Python 友好的高层封装
# ---------------------------------------------------------------------------
def _to_bytes(s):
    if s is None:
        return None
    if isinstance(s, bytes):
        return s
    return s.encode("utf-8")


def _to_str(b):
    if b is None:
        return ""
    if isinstance(b, str):
        return b
    return b.decode("utf-8", errors="replace")


@_synchronized
def get_version():
    return _to_str(_lib.vsCalorieGetVersionAPI())


@_synchronized
def init_alg(username):
    return _lib.vsCalorieInitAlgAPI(_to_bytes(username))


@_synchronized
def add_data(username, mac, ts, temp, humi, status, steps, intensity, realtime_intensity):
    _lib.vsCalorieAddDataAPI(_to_bytes(username), _to_bytes(mac), ts, temp, humi, status, steps, intensity, realtime_intensity)


@_synchronized
def get_calories(username):
    return _lib.vsCalorieGetCaloriesAPI(_to_bytes(username))


@_synchronized
def get_steps(username):
    return _lib.vsCalorieGetStepsAPI(_to_bytes(username))


@_synchronized
def get_status(username):
    return _lib.vsCalorieGetStatusAPI(_to_bytes(username))


@_synchronized
def get_humi(username):
    return _lib.vsCalorieGetHumiAPI(_to_bytes(username))


@_synchronized
def get_temp(username):
    return _lib.vsCalorieGetTempAPI(_to_bytes(username))


@_synchronized
def get_intensity(username):
    return _lib.vsCalorieGetIntensityAPI(_to_bytes(username))


@_synchronized
def get_realtime_intensity(username):
    return _lib.vsCalorieGetRealtimeIntensityAPI(_to_bytes(username))


@_synchronized
def get_fatigue(username):
    return _lib.vsCalorieGetFatigueAPI(_to_bytes(username))


@_synchronized
def get_pressure(username):
    return _lib.vsCalorieGetPressureAPI(_to_bytes(username))


@_synchronized
def get_calories_by_ts(username, ts):
    return _lib.vsCalorieGetCaloriesByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_steps_by_ts(username, ts):
    return _lib.vsCalorieGetStepsByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_status_by_ts(username, ts):
    return _lib.vsCalorieGetStatusByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_humi_by_ts(username, ts):
    return _lib.vsCalorieGetHumiByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_temp_by_ts(username, ts):
    return _lib.vsCalorieGetTempByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_intensity_by_ts(username, ts):
    return _lib.vsCalorieGetIntensityByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_realtime_intensity_by_ts(username, ts):
    return _lib.vsCalorieGetRealtimeIntensityByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_fatigue_by_ts(username, ts):
    return _lib.vsCalorieGetFatigueByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_pressure_by_ts(username, ts):
    return _lib.vsCalorieGetPressureByTsAPI(_to_bytes(username), ts)


@_synchronized
def clear_data(username, ts):
    return _lib.vsCalorieClearDataAPI(_to_bytes(username), ts)


@_synchronized
def get_used_clothes(username, ts):
    return _to_str(_lib.vsCalorieGetUsedClothesAPI(_to_bytes(username), ts))


@_synchronized
def add_history_data(username, mac, ts, temp, humi, status, steps, intensity, realtime_intensity):
    _lib.vsCalorieAddHistoryDataAPI(_to_bytes(username), _to_bytes(mac), ts, temp, humi, status, steps, intensity, realtime_intensity)


@_synchronized
def get_history_calories_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryCaloriesByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_steps_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryStepsByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_status_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryStatusByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_humi_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryHumiByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_temp_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryTempByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_intensity_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryIntensityByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_realtime_intensity_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryRealtimeIntensityByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_fatigue_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryFatigueByTsAPI(_to_bytes(username), ts)


@_synchronized
def get_history_pressure_by_ts(username, ts):
    return _lib.vsCalorieGetHistoryPressureByTsAPI(_to_bytes(username), ts)


@_synchronized
def clear_history_data(username, ts):
    return _lib.vsCalorieClearHistoryDataAPI(_to_bytes(username), ts)


@_synchronized
def get_clothes_num(username):
    return _lib.vsCalorieGetClothesNumAPI(_to_bytes(username))


@_synchronized
def delete_clothes(username, mac):
    return _lib.vsCalorieDeleteClothesAPI(_to_bytes(username), _to_bytes(mac))


@_synchronized
def get_all_usernames():
    return _to_str(_lib.vsCalorieGetAllUsernamesAPI())


@_synchronized
def set_params(code, value):
    return _lib.vsCalorieSetParamsAPI(code, value)


@_synchronized
def humi_to_comfort_level(humi):
    return _lib.vsCalorieHumiToComfortLevelAPI(humi)


@_synchronized
def set_user_info(username, gender, age, height, weight):
    return _lib.vsCalorieSetUserInfoAPI(_to_bytes(username), gender, age, height, weight)


@_synchronized
def init_sleep_alg(username):
    return _lib.vsCalorieInitSleepAlgAPI(_to_bytes(username))


@_synchronized
def add_sleep_stage(username, mac, ts, duration, stage, turn_over_num, temp, steps, awake_num, body_move_num):
    return _lib.vsCalorieAddSleepStageAPI(_to_bytes(username), _to_bytes(mac), ts, duration, stage, turn_over_num, temp, steps, awake_num, body_move_num)


@_synchronized
def get_sleep_info(username):
    info = CSleepInfo()
    ret = _lib.vsCalorieGetSleepInfoAPI(_to_bytes(username), ctypes.byref(info))
    return ret, _sleep_info_to_dict(info)


@_synchronized
def clear_sleep_alg(username):
    return _lib.vsCalorieClearSleepAlgAPI(_to_bytes(username))


@_synchronized
def init_sleep_alg_for_sc01(username):
    return _lib.vsCalorieInitSleepAlgForSC01API(_to_bytes(username))


@_synchronized
def add_sleep_stage_for_sc01(username, mac, ts, duration, temp, humi, steps, strength):
    return _lib.vsCalorieAddSleepStageForSC01API(_to_bytes(username), _to_bytes(mac), ts, duration, temp, humi, steps, strength)


@_synchronized
def get_sleep_info_for_sc01(username):
    info = CSleepInfo()
    ret = _lib.vsCalorieGetSleepInfoForSC01API(_to_bytes(username), ctypes.byref(info))
    return ret, _sleep_info_to_dict(info)


@_synchronized
def clear_sleep_alg_for_sc01(username):
    return _lib.vsCalorieClearSleepAlgForSC01API(_to_bytes(username))


@_synchronized
def init_fall_check_alg(username):
    return _lib.vsInitFallCheckAlgAPI(_to_bytes(username))


@_synchronized
def add_sleep_stage_for_fall_check_alg(username, ts, stage):
    return _lib.vsAddSleepStageForFallCheckAlgAPI(_to_bytes(username), ts, stage)


@_synchronized
def fall_check_alg(username, ts, status):
    return _lib.vsFallCheckAlgAPI(_to_bytes(username), ts, status)


@_synchronized
def clear_fall_check_alg(username):
    return _lib.vsClearFallCheckAlgAPI(_to_bytes(username))


@_synchronized
def init_sleep_alg_for_mattress(username):
    return _lib.vsCalorieInitSleepAlgForMattressAPI(_to_bytes(username))


@_synchronized
def add_sleep_data_for_mattress(username, mac, ts, duration, hr, resp, status, quality, quiet_percent, body_move_percent, p1, p2):
    return _lib.vsCalorieAddSleepDataForMattressAPI(_to_bytes(username), _to_bytes(mac), ts, duration, hr, resp, status, quality, quiet_percent, body_move_percent, p1, p2)


@_synchronized
def get_sleep_info_for_mattress(username):
    info = CSleepInfo()
    ret = _lib.vsCalorieGetSleepInfoForMattressAPI(_to_bytes(username), ctypes.byref(info))
    return ret, _sleep_info_to_dict(info)


@_synchronized
def clear_sleep_alg_for_mattress(username):
    return _lib.vsCalorieClearSleepAlgForMattressAPI(_to_bytes(username))


@_synchronized
def get_fused_sleep_info(username):
    info = CSleepInfo()
    ret = _lib.vsGetFusedSleepInfoAPI(_to_bytes(username), ctypes.byref(info))
    return ret, _sleep_info_to_dict(info)


@_synchronized
def mattress_clear_data(username, ts):
    return _lib.vsMattressClearDataAPI(_to_bytes(username), ts)


@_synchronized
def mattress_add_data(username, mac, ts, hr, resp, status, quality, sbp, dbp):
    return _lib.vsMattressAddDataAPI(_to_bytes(username), _to_bytes(mac), ts, hr, resp, status, quality, sbp, dbp)


@_synchronized
def mattress_add_hrv(username, mac, ts, hrv, quality):
    return _lib.vsMattressAddHrvAPI(_to_bytes(username), _to_bytes(mac), ts, hrv, quality)


@_synchronized
def mattress_add_sleep_stage(username, mac, ts, stage):
    return _lib.vsMattressAddSleepStageAPI(_to_bytes(username), _to_bytes(mac), ts, stage)


@_synchronized
def mattress_get_hrv(username, ts):
    return _lib.vsMattressGetHrvAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_hrv_quality(username, ts):
    return _lib.vsMattressGetHrvQualityAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_sleep_stage(username, ts):
    return _lib.vsMattressGetSleepStageAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_heart_rate(username, ts):
    return _lib.vsMattressGetHeartRateAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_resp_rate(username, ts):
    return _lib.vsMattressGetRespRateAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_sbp(username, ts):
    return _lib.vsMattressGetSbpAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_dbp(username, ts):
    return _lib.vsMattressGetDbpAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_status(username, ts):
    return _lib.vsMattressGetStatusAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_bp_risk(username, ts):
    return _lib.vsMattressGetBpRiskAPI(_to_bytes(username), ts)


@_synchronized
def mattress_clear_history_data(username, ts):
    return _lib.vsMattressClearHistoryDataAPI(_to_bytes(username), ts)


@_synchronized
def mattress_add_history_data(username, mac, ts, hr, resp, status, quality, sbp, dbp):
    return _lib.vsMattressAddHistoryDataAPI(_to_bytes(username), _to_bytes(mac), ts, hr, resp, status, quality, sbp, dbp)


@_synchronized
def mattress_add_history_hrv(username, mac, ts, hrv, quality):
    return _lib.vsMattressAddHistoryHrvAPI(_to_bytes(username), _to_bytes(mac), ts, hrv, quality)


@_synchronized
def mattress_add_history_sleep_stage(username, mac, ts, stage):
    return _lib.vsMattressAddHistorySleepStageAPI(_to_bytes(username), _to_bytes(mac), ts, stage)


@_synchronized
def mattress_get_history_hrv(username, ts):
    return _lib.vsMattressGetHistoryHrvAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_hrv_quality(username, ts):
    return _lib.vsMattressGetHistoryHrvQualityAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_sleep_stage(username, ts):
    return _lib.vsMattressGetHistorySleepStageAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_heart_rate(username, ts):
    return _lib.vsMattressGetHistoryHeartRateAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_resp_rate(username, ts):
    return _lib.vsMattressGetHistoryRespRateAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_sbp(username, ts):
    return _lib.vsMattressGetHistorySbpAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_dbp(username, ts):
    return _lib.vsMattressGetHistoryDbpAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_status(username, ts):
    return _lib.vsMattressGetHistoryStatusAPI(_to_bytes(username), ts)


@_synchronized
def mattress_get_history_bp_risk(username, ts):
    return _lib.vsMattressGetHistoryBpRiskAPI(_to_bytes(username), ts)


@_synchronized
def get_wake_up_event(username):
    return _lib.vsGetWakeUpEventAPI(_to_bytes(username))


@_synchronized
def init_status_statistic_alg(username):
    return _lib.vsCalorieInitStatusStatisticAlgAPI(_to_bytes(username))


@_synchronized
def add_cache_data_for_status_statistic_alg(username, mac, st, ed, stage, turn_over_num, temp, steps, awake_num, body_move_num):
    return _lib.vsCalorieAddCacheDataForStatusStatisticAlgAPI(_to_bytes(username), _to_bytes(mac), st, ed, stage, turn_over_num, temp, steps, awake_num, body_move_num)


@_synchronized
def get_status_info(username):
    buf = (CStatusInfo * 100)()
    num = _lib.vsCalorieGetStatusInfoAPI(_to_bytes(username), buf)
    result = []
    for i in range(max(0, num)):
        s = buf[i]
        result.append({"st": s.st, "ed": s.ed, "status": s.status})
    return result


@_synchronized
def clear_status_statistic_alg(username):
    return _lib.vsCalorieClearStatusStatisticAlgAPI(_to_bytes(username))


@_synchronized
def set_time_zone(username, tz):
    return _lib.vsCalorieSetTimeZoneAPI(_to_bytes(username), tz)


@_synchronized
def set_sync_time(username, ts_list):
    arr = (c_longlong * len(ts_list))(*ts_list)
    return _lib.vsCalorieSetSyncTimeAPI(_to_bytes(username), arr, len(ts_list))


@_synchronized
def set_user_type(username, user_type):
    return _lib.vsCalorieSetUserTypeAPI(_to_bytes(username), user_type)


@_synchronized
def add_prone_sleeping(username, mac, ts, duration):
    return _lib.vsCalorieAddProneSleepingAPI(_to_bytes(username), _to_bytes(mac), ts, duration)


@_synchronized
def get_prone_sleeping_count(username):
    return _lib.vsCalorieGetProneSleepingCountAPI(_to_bytes(username))


# ---------------------------------------------------------------------------
# 辅助: CSleepInfo -> dict
# ---------------------------------------------------------------------------
def _sleep_info_to_dict(info):
    stages = []
    for i in range(info.sleep_stage_num):
        s = info.sleep_stage_list[i]
        stages.append({
            "start_ts": s.start_ts,
            "stop_ts": s.stop_ts,
            "stage": s.stage,
            "turn_over_num": s.turn_over_num,
            "temp": s.temp,
            "steps": s.steps,
            "awake_num": s.awake_num,
            "body_move_num": s.body_move_num,
        })
    return {
        "score": info.score,
        "sleep_ts": info.sleep_ts,
        "awake_ts": info.awake_ts,
        "sleep_duration": info.sleep_duration,
        "awake_count": info.awake_count,
        "awake_percent": info.awake_percent,
        "rem_percent": info.rem_percent,
        "light_percent": info.light_percent,
        "deep_percent": info.deep_percent,
        "awake_duration": info.awake_duration,
        "rem_duration": info.rem_duration,
        "light_duration": info.light_duration,
        "deep_duration": info.deep_duration,
        "turn_over_num": info.turn_over_num,
        "body_movement_num": info.body_movement_num,
        "sleep_stage_list": stages,
    }
