# -*- coding: utf-8 -*-
"""
算法API模块
封装 vs_dll_api.dll的所有接口

说明: 结构体/配置为纯 ctypes、零第三方依赖, 直接导入;
VSAlgorithmApi 依赖业务层(会间接引入 numpy 等), 改为惰性导入(PEP 562),
避免仅需 DLL 结构体或 DLL 路径配置时被额外的第三方依赖链拖累。
"""
import importlib

from .dll_config import DLL_DIR, DLL_NAME, DLL_PATH, PROJECT_ROOT
from .dll_structs import (
    CStatusInfo,
    SleepStageInfo,
    SleepInfo,
    AlgErrorCode,
    ConfigCode,
    MotionStatus,
    LieStatus,
    ComfortLevel,
    INVALID_FLOAT,
    INVALID_INT,
    ERROR_CODE_DESC,
    get_error_desc
)

# 延迟导入，避免循环依赖
_vs_api_instance = None

def _get_vs_api():
    """懒加载获取vs_api实例"""
    global _vs_api_instance
    if _vs_api_instance is None:
        from .vs_dll_api import VSAlgorithmApi
        _vs_api_instance = VSAlgorithmApi()
    return _vs_api_instance

# 为了兼容旧代码，提供懒加载的 vs_api 属性
class _LazyVSApi:
    """懒加载包装器"""
    def __getattr__(self, name):
        return getattr(_get_vs_api(), name)

    def __setattr__(self, name, value):
        if name == '_wrapped':
            self.__dict__[name] = value
        else:
            setattr(_get_vs_api(), name, value)

vs_api = _LazyVSApi()


def __getattr__(name):
    """VSAlgorithmApi 按需导入，其余仍按常规模块属性查找"""
    if name == "VSAlgorithmApi":
        value = importlib.import_module(".vs_dll_api", __name__).VSAlgorithmApi
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "CStatusInfo",
    "VSAlgorithmApi",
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
    "DLL_DIR",
    "DLL_NAME",
    "DLL_PATH",
    "PROJECT_ROOT",
]
