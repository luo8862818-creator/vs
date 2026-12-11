# -*- coding: utf-8 -*-
"""
DLL数据结构定义
ctypes基础结构体、错误码、常量，无业务校验与异常封装
"""
from ctypes import Structure, c_int, c_longlong, c_float, c_char_p, POINTER

# ====================== 睡眠结构体 ======================
class SleepStageInfo(Structure):
    _fields_ = [
        ("stage", c_int),
        ("start_ts", c_longlong),
        ("stop_ts", c_longlong),
        ("turn_over_num", c_int),
        ("temp", c_float),
        ("steps", c_int),
        ("awake_num", c_int),
        ("body_move_num", c_int)
    ]

class SleepInfo(Structure):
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
        ("sleep_stage_num", c_int)
    ]

# ====================== 状态统计结构体 ======================
class CStatusInfo(Structure):
    _fields_ = [
        ("st", c_longlong),      # 开始时间
        ("ed", c_longlong),      # 结束时间
        ("status", c_int)        # 状态值，0表示安静，1表示活跃
    ]

# ====================== 错误码常量 ======================
class AlgErrorCode:
    SUCCESS = 0
    ERR_TS_TOO_SMALL = -1
    ERR_TS_TOO_LARGE = -2
    ERR_TS_EARLY = -3
    ERR_NO_USER_DATA = -4
    ERR_NO_DEVICE = -5
    ERR_NO_DATA = -6
    ERR_NO_USER = -7
    ERR_NO_CLOTH = -10
    ERR_ABNORMAL = -255
    ERR_TEMP_TOO_SMALL = -100
    ERR_TEMP_TOO_LARGE = -101
    ERR_HUMI_TOO_SMALL = -102
    ERR_HUMI_TOO_LARGE = -103
    ERR_STEPS_TOO_SMALL = -104
    ERR_STEPS_TOO_LARGE = -105
    ERR_INTENSITY_TOO_SMALL = -106
    ERR_INTENSITY_TOO_LARGE = -107
    ERR_REALTIME_INTENSITY_TOO_SMALL = -108
    ERR_REALTIME_INTENSITY_TOO_LARGE = -109
    ERR_STATUS_ABNORMAL = -110

# ====================== 参数配置码 ======================
class ConfigCode:
    DIFF_TEMP_THRESHOLD = 1
    MOTION_WINDOW_DURATION = 2
    DIFF_TEMP_WINDOW_DURATION = 3
    DIFF_TEMP_MIN = 0
    DIFF_TEMP_MAX = 255
    WINDOW_MIN = 0
    WINDOW_MAX = 60 * 60 * 1000

# ====================== 枚举常量 ======================
class MotionStatus:
    IDLE = 0
    WALKING = 1
    RUNNING = 2
    EXERCISE = 3

class LieStatus:
    UNKNOWN = 0
    BACK = 1
    SIDE = 2
    ABDOMEN = 3

class ComfortLevel:
    COMFORTABLE = 0
    SLIGHT_UNCOMFORTABLE = 1
    UNCOMFORTABLE = 2
    VERY_UNCOMFORTABLE = 3

# 无效值
INVALID_FLOAT = -9999.0
INVALID_INT = -9999

# 错误描述映射（仅查询，不做校验抛错）
ERROR_CODE_DESC = {
    AlgErrorCode.SUCCESS: "成功",
    AlgErrorCode.ERR_TS_TOO_SMALL: "时间戳太小",
    AlgErrorCode.ERR_TS_TOO_LARGE: "时间戳太大",
    AlgErrorCode.ERR_TS_EARLY: "传入时间戳早于数据库中最早时间",
    AlgErrorCode.ERR_NO_USER_DATA: "该用户下数据为空",
    AlgErrorCode.ERR_NO_DEVICE: "数据库中找不到对应MAC地址的设备",
    AlgErrorCode.ERR_NO_DATA: "查询不到指定数据",
    AlgErrorCode.ERR_NO_USER: "数据库中用户列表为空",
    AlgErrorCode.ERR_NO_CLOTH: "衣服未穿着",
    AlgErrorCode.ERR_ABNORMAL: "异常报错",
    AlgErrorCode.ERR_TEMP_TOO_SMALL: "温度太小，小于最小值",
    AlgErrorCode.ERR_TEMP_TOO_LARGE: "温度太大，大于最大值",
    AlgErrorCode.ERR_HUMI_TOO_SMALL: "湿度太小，小于最小值",
    AlgErrorCode.ERR_HUMI_TOO_LARGE: "湿度太大，大于最大值",
    AlgErrorCode.ERR_STEPS_TOO_SMALL: "步数太小，小于最小值",
    AlgErrorCode.ERR_STEPS_TOO_LARGE: "步数太大，大于最大值",
    AlgErrorCode.ERR_INTENSITY_TOO_SMALL: "运动强度太小，小于最小值",
    AlgErrorCode.ERR_INTENSITY_TOO_LARGE: "运动强度太大，大于最大值",
    AlgErrorCode.ERR_REALTIME_INTENSITY_TOO_SMALL: "实时运动强度太小，小于最小值",
    AlgErrorCode.ERR_REALTIME_INTENSITY_TOO_LARGE: "实时运动强度太大，大于最大值",
    AlgErrorCode.ERR_STATUS_ABNORMAL: "运动状态数值异常，不在正常运动状态内"
}

def get_error_desc(error_code: int) -> str:
    """仅查询错误文本，无校验、无抛异常"""
    return ERROR_CODE_DESC.get(error_code, f"未知错误码({error_code})")