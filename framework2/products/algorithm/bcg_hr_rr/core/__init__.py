# -*- coding: utf-8 -*-
"""
核心模块
提供算法API封装、业务服务和工具函数
"""


from .api import (
    VSAlgorithmApi, AlgErrorCode, ConfigCode, ERROR_CODE_DESC, get_error_desc, VALUE_LIST,
    BodyState, RespState, SleepStage, DeviceType, HrvResultIndex, HrvQualityLevel, BpInvalidValue,
    RawBcgErrorCode,
)
from .business import HeartRateBusiness, RespirationBiz
from .model import WorkflowResult
from .utils import AssertUtil, Logger, GlobalLogConfig, HeartRespUtil

__all__ = [ 
    # API相关 (ctypes结构体，用于DLL交互)
    'VSAlgorithmApi',
    'AlgErrorCode',
    'ConfigCode',
    'ERROR_CODE_DESC',
    'get_error_desc',
    'VALUE_LIST',
    'BodyState',
    'RespState',
    'SleepStage',
    'DeviceType',
    'HrvResultIndex',
    'HrvQualityLevel',
    'BpInvalidValue',
    'RawBcgErrorCode',
    # 业务类
    'HeartRateBusiness',
    'RespirationBiz',
    # 模型类 (数据类，用于业务逻辑)
    'WorkflowResult',
    # 断言工具类
    'AssertUtil',
    # 工具类
    'Logger',
    'GlobalLogConfig',
    'HeartRespUtil',
]
