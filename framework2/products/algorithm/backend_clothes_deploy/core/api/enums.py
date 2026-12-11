# -*- coding: utf-8 -*-
"""业务返回码、枚举、常量（对标 backend_clothes/core/api/dll_structs.py）。

纯常量定义，无业务校验与异常封装。所有 IntResponse.value 的语义以此为准。
对齐 gRPC接口文档.md 第 3.5 节与 AlgErrorCode。
"""


class AlgErrorCode:
    """IntResponse.value 业务返回码。"""
    SUCCESS = 0
    # -1 ~ -8 时间/数据错误
    ERR_TS_TOO_SMALL = -1        # 时间戳低于下界
    ERR_TS_TOO_LARGE = -2        # 时间戳高于上界
    ERR_TS_EARLY = -3            # 时间戳早于数据库最早时间
    ERR_NO_USER_DATA = -4        # 该用户下数据为空
    ERR_NO_DEVICE = -5           # 数据库中找不到对应 MAC/用户
    ERR_NO_DATA = -6             # 查询不到指定数据
    ERR_NO_USER = -7             # 用户名为空
    ERR_TS_GAP_TOO_SMALL = -8    # 时间戳间隔过小
    # -10
    ERR_NO_CLOTH = -10           # 衣服未穿着告警
    # -100 ~ -111 参数越界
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
    # -255 内部异常
    ERR_ABNORMAL = -255


class ConfigCode:
    """SetParams 的 code。"""
    DIFF_TEMP_THRESHOLD = 1
    MOTION_WINDOW_DURATION = 2
    DIFF_TEMP_WINDOW_DURATION = 3


class SleepStage:
    """睡眠阶段枚举。"""
    AWAKE = 0
    REM = 1
    LIGHT = 2
    DEEP = 3


class MotionStatus:
    """运动状态。"""
    IDLE = 0
    WALKING = 1
    RUNNING = 2
    EXERCISE = 3


class ComfortLevel:
    """HumiToComfortLevel 返回。"""
    DRY = -1
    COMFORT = 0
    WET = 1


# SetParams 特殊返回：成功=1，失败=0（与常规返回码相反）
SETPARAMS_OK = 1
SETPARAMS_FAIL = 0

# 床垫查询无数据约定值
MATTRESS_NO_DATA = -1

# 无效值
INVALID_FLOAT = -9999.0
INVALID_INT = -9999

# 错误码描述（仅查询，不做校验抛错）
ERROR_CODE_DESC = {
    AlgErrorCode.SUCCESS: "成功",
    AlgErrorCode.ERR_TS_TOO_SMALL: "时间戳低于下界",
    AlgErrorCode.ERR_TS_TOO_LARGE: "时间戳高于上界",
    AlgErrorCode.ERR_TS_EARLY: "时间戳早于数据库最早时间",
    AlgErrorCode.ERR_NO_USER_DATA: "该用户下数据为空",
    AlgErrorCode.ERR_NO_DEVICE: "找不到对应 MAC/用户",
    AlgErrorCode.ERR_NO_DATA: "查询不到指定数据",
    AlgErrorCode.ERR_NO_USER: "用户名为空",
    AlgErrorCode.ERR_TS_GAP_TOO_SMALL: "时间戳间隔过小",
    AlgErrorCode.ERR_NO_CLOTH: "衣服未穿着",
    AlgErrorCode.ERR_ABNORMAL: "算法内部异常",
    AlgErrorCode.ERR_TEMP_TOO_SMALL: "温度越界(小)",
    AlgErrorCode.ERR_TEMP_TOO_LARGE: "温度越界(大)",
    AlgErrorCode.ERR_HUMI_TOO_SMALL: "湿度越界(小)",
    AlgErrorCode.ERR_HUMI_TOO_LARGE: "湿度越界(大)",
    AlgErrorCode.ERR_STEPS_TOO_SMALL: "步数越界(小)",
    AlgErrorCode.ERR_STEPS_TOO_LARGE: "步数越界(大)",
    AlgErrorCode.ERR_INTENSITY_TOO_SMALL: "强度越界(小)",
    AlgErrorCode.ERR_INTENSITY_TOO_LARGE: "强度越界(大)",
    AlgErrorCode.ERR_REALTIME_INTENSITY_TOO_SMALL: "实时强度越界(小)",
    AlgErrorCode.ERR_REALTIME_INTENSITY_TOO_LARGE: "实时强度越界(大)",
    AlgErrorCode.ERR_STATUS_ABNORMAL: "运动状态异常",
}


def get_error_desc(code: int) -> str:
    """仅查询错误文本，无校验、无抛异常。"""
    return ERROR_CODE_DESC.get(code, "未知错误码(%d)" % code)
