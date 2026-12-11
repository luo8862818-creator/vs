# -*- coding: utf-8 -*-
"""
算法API模块
封装vs_dll_api.dll的所有接口
"""

from .vs_dll_api import VSAlgorithmApi
from .dll_structs import (
    AlgErrorCode,
    ConfigCode,
    ERROR_CODE_DESC,
    get_error_desc,
    VALUE_LIST,
    BodyState,
    RespState,
    SleepStage,
    DeviceType,
    HrvResultIndex,
    HrvQualityLevel,
    BpInvalidValue,
    RawBcgErrorCode,
)

__all__ = [
    "VSAlgorithmApi",
    "AlgErrorCode",
    "ConfigCode",
    "ERROR_CODE_DESC",
    "get_error_desc",
    "VALUE_LIST",
    "BodyState",
    "RespState",
    "SleepStage",
    "DeviceType",
    "HrvResultIndex",
    "HrvQualityLevel",
    "BpInvalidValue",
    "RawBcgErrorCode",
]
