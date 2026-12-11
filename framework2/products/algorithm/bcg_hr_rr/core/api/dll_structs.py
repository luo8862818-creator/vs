# -*- coding: utf-8 -*-
"""
DLL数据结构定义
ctypes基础结构体、错误码、常量，无业务校验与异常封装
"""
import ctypes
from ctypes import c_float, c_int, c_longlong, POINTER


# ====================== 参数配置码 ======================


class ConfigCode:    
    FTR_PRECISION = c_float  # 算法中涉及的运算精度
    HR_MAX_NUM = 5  # 心率计算平滑窗口大小
    HR_MAX = 200  # 心率计算结果上限
    HR_MIN = 40  # 心率计算结果下限
    RESP_NUM = 5  # 呼吸计算平滑窗口大小
    RESP_MAX = 100  # 呼吸计算结果上限
    RESP_MIN = 0  # 呼吸计算结果下限


# ====================== 状态枚举 ======================

class BodyState:
    """心率BCG活动状态 (1.1.8 getBcgStatusAPI)"""
    BODY_UNKNOWN = 0  # 未知
    NO_PERSON = 1     # 无人
    QUIET = 2         # 安静
    ACTIVATE = 3      # 体动


class RespState:
    """呼吸BCG活动状态 (1.1.9 getRespStatusAPI)"""
    UNKNOWN = 0  # 未知
    BREATH = 1   # 呼吸
    APNEA = 2    # 呼吸暂停


class SleepStage:
    """睡眠分期阶段 (1.1.17 getSleepStageAPI)"""
    WAKE_STAGE = 1   # 清醒
    REM_STAGE = 2    # REM
    LIGHT_STAGE = 3  # 浅睡
    DEEP_STAGE = 4   # 深睡


class DeviceType:
    """设备类型 (1.1.6 setBcgAlgDeviceTypeAPI / 1.1.15 getBcgAlgDeviceTypeAPI)"""
    ROUND_STOOL = 0  # 圆凳
    MATTRESS = 1     # 床垫
    CHAIR = 2        # 椅子
    SQUARE_STOOL = 3 # 方凳
    UNKNOWN = 4      # 未知


# ====================== HRV结果数组索引 (1.1.16 getBcgHrvResultAPI) ======================

class HrvResultIndex:
    """getBcgHrvResultAPI 输出数组索引定义, 数组长度>=8"""
    MEANNN = 0        # 平均NN间期, 单位ms
    SDNN = 1          # NN间期标准差, 单位ms
    RMSSD = 2         # 相邻NN间期差值均方根, 单位ms
    PNN50 = 3         # 相邻NN间期差值绝对值大于50ms的比例, 单位%
    SDSD = 4          # 相邻NN间期差值标准差, 单位ms
    NN_COUNT = 5      # NN间期数量
    QUALITY = 6       # HRV数据质量, 范围0~100
    QUALITY_LEVEL = 7 # HRV质量等级, 0-无效, 1-可用, 2-高精度


class HrvQualityLevel:
    """HRV质量等级"""
    INVALID = 0   # 无效
    USABLE = 1    # 可用
    HIGH_PREC = 2 # 高精度


class BpInvalidValue:
    """血压无效值 (1.1.18/1.1.19)"""
    NO_RESULT = 255  # 算法尚未产生有效血压结果或血压功能未启用


class RawBcgErrorCode:
    """原始BCG数据传入返回码 (1.1.20 setRawBcgData)"""
    SUCCESS = 0        # 输入成功
    NAN = -1           # 输入为NaN
    INF = -2           # 输入为无穷值
    OUT_OF_RANGE = -3  # 输入超出0~16383
    TOO_LARGE = -4     # 输入值异常大



# ====================== 错误码常量 ======================
class AlgErrorCode:
    SUCCESS = 0
    
# 错误描述映射（仅查询，不做校验抛错）
ERROR_CODE_DESC = {
    AlgErrorCode.SUCCESS: "成功",
}

def get_error_desc(error_code: int) -> str:
    """仅查询错误文本，无校验、无抛异常"""
    return ERROR_CODE_DESC.get(error_code, f"未知错误码({error_code})") 

# ====================== 参数配置码 ======================
# 状态码
code_0_status = 3
code_1_status = 100
code_2_signal_quality = 35
code_3_window_size = 30
code_4_step_size = 2
code_5_status_step = 2
code_6_sample_rate = 64
code_7_stable_hr = 180
code_8_out_hr = 4
code_9_low_freq = 4
code_10_high_freq = 11
code_20_resp_stop_size = 10
code_21_resp_stop_thresh = 1400
code_22_resp_minus = 10

VALUE_LIST = [
                code_0_status,
                code_1_status,
                code_2_signal_quality,
                code_3_window_size,
                code_4_step_size,
                code_5_status_step,
                code_6_sample_rate,
                code_7_stable_hr,
                code_8_out_hr,
                code_9_low_freq,
                code_10_high_freq,
                code_20_resp_stop_size,
                code_21_resp_stop_thresh,
                code_22_resp_minus
            ]
# 参数映射表

PARAMS_MAP = [
    (0, code_0_status),
    (1, code_1_status),
    (2, code_2_signal_quality),
    (3, code_3_window_size),
    (4, code_4_step_size),
    (5, code_5_status_step),
    (6, code_6_sample_rate),
    (7, code_7_stable_hr),
    (8, code_8_out_hr),
    (9, code_9_low_freq),
    (10, code_10_high_freq),
    (20, code_20_resp_stop_size),
    (21, code_21_resp_stop_thresh),
    (22, code_22_resp_minus)
]
   