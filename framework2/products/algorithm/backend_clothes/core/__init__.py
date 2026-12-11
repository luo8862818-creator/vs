# -*- coding: utf-8 -*-
"""
核心模块
提供算法API封装、业务服务和工具函数

说明: 全部导出改为惰性导入(PEP 562), 各子模块只在实际访问对应名称时才加载,
避免仅需 ctypes 结构体/DLL 配置时被业务层(间接依赖 numpy 等)拖累。
"""
import importlib

_BUSINESS_NAMES = (
    "StatusStatisticBusiness",
    "SleepBusiness",
    "TemperatureBusiness",
    "StepsBusiness",
    "CalorieBusiness",
    "StatusBusiness",
    "HumidityBusiness",
    "IntensityBusiness",
    "FatigueBusiness",
    "PressureBusiness",
    "RealtimeIntensityBusiness",
    "ComfortLevelBusiness",
    "ClothDetectionBusiness",
)

_API_NAMES = (
    "VSAlgorithmApi",
    "CStatusInfo",
    "SleepStageInfo",
    "SleepInfo",
    "AlgErrorCode",
    "ConfigCode",
    "MotionStatus",
    "LieStatus",
    "ComfortLevel",
    "INVALID_FLOAT",
    "INVALID_INT",
    "ERROR_CODE_DESC",
    "get_error_desc",
)

# 导出名 -> (模块, 模块内真实属性名)
_MODEL_NAMES = {
    "Status": "Status",
    "ModelLieStatus": "LieStatus",
    "SleepData": "SleepData",
}

_UTIL_NAMES = (
    "AssertUtil",
    "Logger",
    "SleepUtil",
)


def __getattr__(name):
    if name in _BUSINESS_NAMES:
        module_name, attr = "core.business", name
    elif name in _API_NAMES:
        module_name, attr = "core.api", name
    elif name in _MODEL_NAMES:
        module_name, attr = "core.model", _MODEL_NAMES[name]
    elif name in _UTIL_NAMES:
        module_name, attr = "core.utils", name
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    value = getattr(importlib.import_module(module_name), attr)
    globals()[name] = value
    return value


__all__ = [
    # 业务类
    'StatusStatisticBusiness',
    'SleepBusiness',
    'TemperatureBusiness',
    'StepsBusiness',
    'CalorieBusiness',
    'StatusBusiness',
    'HumidityBusiness',
    'IntensityBusiness',
    'FatigueBusiness',
    'PressureBusiness',
    'RealtimeIntensityBusiness',
    'ComfortLevelBusiness',
    'ClothDetectionBusiness',
    # API相关 (ctypes结构体，用于DLL交互)
    'VSAlgorithmApi',
    'CStatusInfo',
    'SleepStageInfo',
    'SleepInfo',
    'AlgErrorCode',
    'ConfigCode',
    'MotionStatus',
    'LieStatus',
    'ComfortLevel',
    'INVALID_FLOAT',
    'INVALID_INT',
    'ERROR_CODE_DESC',
    'get_error_desc',
    # 模型类 (数据类，用于业务逻辑)
    'Status',
    'ModelLieStatus',
    'SleepData',
    # 断言工具类
    'AssertUtil',
    # 工具类
    'Logger',
    # 睡眠工具类
    'SleepUtil',
]
