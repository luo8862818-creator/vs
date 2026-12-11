# -*- coding: utf-8 -*-
"""
simple_test.py — Fusion Pipeline API 基础使用示例
============================================================
本文件旨在为测试提供一个没有任何额外交互逻辑、纯粹展示 API 连接方式的示例：
1. 如何定义 ctypes 结构体并映射 C API；
2. 如何初始化 DLL；
3. 如何使用 pipeline_push_sample 安全地逐帧推送数据并处理错误码；
4. 如何在结束时正确释放资源。
"""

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

# ============================================================
# 单文件演示
# ============================================================

def main():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # 环境绝对路径
    FUSION_DLL_PATH = r"D:\My_test\fusion_blood\libs\fusion_pipeline.dll"
    HR_DLL_PATH = r"D:\My_test\fusion_blood\libs\libvs_bcg_alg_v1_1_9_20251208_for_test.dll"
    TABLE_PATH = r"D:\My_test\fusion_blood\scripts\curve_data.txt"
    CALIB_FILE = os.path.join(BASE_DIR, "user_calibration.dat")
    
    # 用于演示的数据文件
    TEST_DATA_FILE = r"D:\My_test\fusion_blood\datas\original_datas\testdata\gain1-168-80.txt"

    print("--- 步骤 1: 实例化 API 模型 ---")
    try:
        api = FusionAPI(FUSION_DLL_PATH)
    except Exception as e:
        print(f"DLL加载异常: {e}")
        return

    print("--- 步骤 2: 初始化 Pipeline 配置 ---")
    cfg = FusionConfig(
        dll_path = HR_DLL_PATH.encode('utf-8'),
        table_path = TABLE_PATH.encode('utf-8'),
        sampling_rate = 64,
        hr_interval_sec = 2,
        bp_interval_sec = 15,
        hr_offset = 8192.0, # 心率算法要求原样波形输入，因此需要加上8192
        device_type = 0,
        calib_path = CALIB_FILE.encode('utf-8')
    )
    
    init_err = api.init(cfg)
    if init_err != PIPELINE_OK:
        print(f"[错误] 管道初始化失败，错误码：{init_err}")
        return
    print("[成功] 管道初始化完成\n")

    print(f"--- 步骤 3: 模拟从文件中逐行读取并在 64Hz 下推流 ---")
    if not os.path.exists(TEST_DATA_FILE):
        print(f"[警告] {TEST_DATA_FILE} 不存在。请修改此路径以喂入真实波形。此处跳过数据推流阶段。")
    else:
        # 创建复用结果的结构体对象
        res = FusionResult()

        with open(TEST_DATA_FILE, "r", encoding="utf-8") as f:
            for line_index, line in enumerate(f):
                try:
                    # 假设 txt 格式为： 波形值 挡位 (空格/Tab/逗号分隔)，单列波形亦可
                    cols = line.strip().split()
                    if not cols: continue
                    
                    wave_val = float(cols[0])
                    gear_val = int(cols[1]) if len(cols) > 1 else 4
                    
                    # 最核心的调用：推送数据。
                    # 注意传入的 wave_val 应是去除 8192 直流偏置后的差分值 (也就是在 0 上下波动的值)
                    triggered = api.push_sample(wave_val, gear_val, res)
                    
                    # 返回 true 仅代表“满足了 BP 汇报周期(例如15s)” 或 “触发了严重的防注入错误拦截”
                    if triggered:
                        # 1. 优先校验错误码
                        if res.error_code != PIPELINE_OK:
                            msg = res.message.decode('utf-8', 'ignore')
                            print(f"[第 {line_index} 行] 触发异常 | 错误码: {res.error_code} | 原因: {msg}")
                        
                        # 2. 如果没有严重错误，验证 BP 输出结果
                        elif res.bp_success:
                            print(f"[{line_index} 行 触发输出] "
                                  f"SP: {res.systolic}, DP: {res.diastolic}, "
                                  f"HR: {res.heart_rate:.1f}, SQI: {res.quality_score:.1f}")
                        else:
                            # 如无异常且未使用错误码中断，但由于信噪比差未产出结果时的静默丢弃
                            pass
                            
                except ValueError:
                    continue

    print("\n--- 步骤 4: 结束测试，安全释放资源 ---")
    api.destroy()
    print("[成功] 资源已释放，演示结束。")

if __name__ == "__main__":
    main()
