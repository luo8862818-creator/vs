import ctypes
import os
import sys

# ============================================================
# C 错误码枚举映射常量 PipelineErrorCode
# ============================================================
PIPELINE_OK = 0
PIPELINE_ERR_NULL_POINTER = -1
PIPELINE_ERR_INVALID_PARAM = -2
PIPELINE_ERR_DLL_LOAD_FAILED = -3
PIPELINE_ERR_DLL_SYMBOL_MISSING = -4
PIPELINE_ERR_TABLE_LOAD_FAILED = -5
PIPELINE_ERR_MEM_ALLOC_FAILED = -6
PIPELINE_ERR_NOT_INITIALIZED = -7
PIPELINE_ERR_JPEAK_EXTRACTION_FAILED = -8
PIPELINE_ERR_PREDICTION_FAILED = -9
PIPELINE_ERR_FILE_IO_FAILED = -10
PIPELINE_ERR_HR_NOT_STABLE = -11
PIPELINE_ERR_OUT_OF_RANGE = -12
PIPELINE_ERR_MALICIOUS_LENGTH = -13

# ============================================================
# C 数据结构
# ============================================================

class FusionConfig(ctypes.Structure):
    _fields_ = [
        ("dll_path",        ctypes.c_char_p),
        ("table_path",      ctypes.c_char_p),
        ("sampling_rate",   ctypes.c_size_t),
        ("hr_interval_sec", ctypes.c_size_t),
        ("bp_interval_sec", ctypes.c_size_t),
        ("hr_offset",       ctypes.c_double),
        ("device_type",     ctypes.c_int),
        ("calib_path",      ctypes.c_char_p),
    ]

class FusionResult(ctypes.Structure):
    _fields_ = [
        ("heart_rate",    ctypes.c_double),
        ("systolic",      ctypes.c_int),
        ("diastolic",     ctypes.c_int),
        ("quality_score", ctypes.c_double),
        ("is_valid",      ctypes.c_bool),
        ("bp_success",    ctypes.c_bool),
        ("error_code",    ctypes.c_int),
        ("message",       ctypes.c_char * 256),
    ]

# ============================================================
# API 封装
# ============================================================

class FusionAPI:
    def __init__(self, dll_path: str):
        """加载 DLL 并映射所有可用接口"""
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"未找到 Fusion 核心 DLL: {dll_path}")
            
        self._lib = ctypes.CDLL(dll_path)
        
        # pipeline_init
        self._lib.pipeline_init.argtypes = [ctypes.POINTER(FusionConfig)]
        self._lib.pipeline_init.restype = ctypes.c_int
        
        # pipeline_push_sample
        self._lib.pipeline_push_sample.argtypes = [ctypes.c_double, ctypes.c_int, ctypes.POINTER(FusionResult)]
        self._lib.pipeline_push_sample.restype = ctypes.c_bool
        
        # pipeline_destroy
        self._lib.pipeline_destroy.argtypes = []
        self._lib.pipeline_destroy.restype = None
        
        # pipeline_apply_user_calibration
        self._lib.pipeline_apply_user_calibration.argtypes = [ctypes.c_int, ctypes.c_int]
        self._lib.pipeline_apply_user_calibration.restype = ctypes.c_int
        
        self._lib.pipeline_clear_calibration.argtypes = []
        self._lib.pipeline_clear_calibration.restype = ctypes.c_int

    def init(self, config: FusionConfig) -> int:
        """初始化管道"""
        return self._lib.pipeline_init(ctypes.byref(config))

    def push_sample(self, wave: float, gear: int, result_ref: FusionResult) -> bool:
        """推送单帧数据。当返回 True 时，应审查 result_ref 中的 error_code 和 bp_success"""
        return self._lib.pipeline_push_sample(ctypes.c_double(wave), ctypes.c_int(gear), ctypes.byref(result_ref))

    def apply_calibration(self, systolic: int, diastolic: int) -> int:
        return self._lib.pipeline_apply_user_calibration(systolic, diastolic)

    def clear_calibration(self) -> int:
        return self._lib.pipeline_clear_calibration()

    def destroy(self):
        """清理资源"""
        self._lib.pipeline_destroy()