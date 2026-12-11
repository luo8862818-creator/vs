# -*- coding: utf-8 -*-
"""
test_pipeline.py — Fusion Pipeline Manager 交互式测试脚本
============================================================

功能：
1. 交互式输入：支持输入 txt 路径、'n' (退出)、'clear' (清除校正)。
2. 用户校正：预测完成后可输入真实血压值（如 130-80）进行校正。
3. 持久化：校正值保存在 user_calibration.dat 中，跨运行有效。
"""

import ctypes
import numpy as np
import os
import sys 

# ============================================================
# 路径与配置
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FUSION_DLL = r"D:\My_test\fusion_blood\libs\fusion_pipeline.dll"
HR_DLL = r"D:\My_test\fusion_blood\libs\libvs_bcg_alg_v1_1_9_20251208_for_test.dll"
TABLE_PATH = r"D:\My_test\BCG血压算法库\Fusion 提测\curve_data.txt"
CALIB_FILE = os.path.join(BASE_DIR, "user_calibration.dat")

# ============================================================
# 错误码映射
# ============================================================
ERROR_MAP = {
    0: "PIPELINE_OK (成功)",
    -1: "PIPELINE_ERR_NULL_POINTER (空指针异常)",
    -2: "PIPELINE_ERR_INVALID_PARAM (非法参数)",
    -3: "PIPELINE_ERR_DLL_LOAD_FAILED (DLL加载失败)",
    -4: "PIPELINE_ERR_DLL_SYMBOL_MISSING (DLL符号缺失)",
    -5: "PIPELINE_ERR_TABLE_LOAD_FAILED (血压查表加载失败)",
    -6: "PIPELINE_ERR_MEM_ALLOC_FAILED (内存分配失败)",
    -7: "PIPELINE_ERR_NOT_INITIALIZED (管道未初始化)",
    -8: "PIPELINE_ERR_JPEAK_EXTRACTION_FAILED (J峰提取失败)",
    -9: "PIPELINE_ERR_PREDICTION_FAILED (血压预测失败)",
    -10: "PIPELINE_ERR_FILE_IO_FAILED (文件读写失败)",
    -11: "PIPELINE_ERR_HR_NOT_STABLE (心率未稳定)",
    -12: "PIPELINE_ERR_OUT_OF_RANGE (输入数据越界)",
    -13: "PIPELINE_ERR_MALICIOUS_LENGTH (非法连续时间长度)",
}

# ============================================================
# ctypes 结构体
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
# DLL 交互
# ============================================================

def load_lib():
    if not os.path.exists(FUSION_DLL):
        print(f"[错误] 找不到 DLL: {FUSION_DLL}")
        return None
    lib = ctypes.CDLL(FUSION_DLL)
    
    lib.pipeline_init.argtypes = [ctypes.POINTER(FusionConfig)]
    lib.pipeline_init.restype = ctypes.c_int
    
    lib.pipeline_push_sample.argtypes = [ctypes.c_double, ctypes.c_int, ctypes.POINTER(FusionResult)]
    lib.pipeline_push_sample.restype = ctypes.c_bool
    
    lib.pipeline_destroy.argtypes = []
    lib.pipeline_destroy.restype = None
    
    lib.pipeline_apply_user_calibration.argtypes = [ctypes.c_int, ctypes.c_int]
    lib.pipeline_apply_user_calibration.restype = ctypes.c_int
    
    lib.pipeline_clear_calibration.argtypes = []
    lib.pipeline_clear_calibration.restype = ctypes.c_int
    
    return lib

def read_bcg_data(path):
    wave, gears = [], []
    if not os.path.exists(path):
        return None, None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            cols = line.strip().split()
            try:
                wave.append(float(cols[0]))
                gears.append(int(cols[1]) if len(cols) >= 2 else 1)
            except: continue
    return np.array(wave, dtype=np.float64), np.array(gears, dtype=np.int32)

# ============================================================
# 交互主逻辑
# ============================================================

def main():
    lib = load_lib()
    if not lib: return

    print("\n" + "="*50)
    print("  Fusion Pipeline 交互式测试程序")
    print(f"  - 校正文件位置: {CALIB_FILE}")
    print("  - 输入本地 txt 路径开始预测")
    print("  - 输入 'clear' 清除校正值")
    print("  - 输入 'n' 退出程序")
    print("="*50)

    while True:
        prompt = input("\n请指定输入 (文件路径/clear/n): ").strip()
        if not prompt: continue
        
        lower_p = prompt.lower()
        if lower_p == 'n':
            print("退出程序。")
            break
        
        if lower_p == 'clear':
            # 1. 物理删除文件 (由 Python 处理 Unicode 路径更可靠)
            if os.path.exists(CALIB_FILE):
                try:
                    os.remove(CALIB_FILE)
                    print(f"[OK] 校正文件已物理删除: {CALIB_FILE}")
                except Exception as e:
                    print(f"[警告] 无法物理删除文件: {e}")
            
            # 2. 调用 C API 清除内存中的校正状态
            cfg = FusionConfig(
                dll_path = HR_DLL.encode('utf-8'),
                table_path = TABLE_PATH.encode('utf-8'),
                sampling_rate = 64,
                hr_interval_sec = 2,
                bp_interval_sec = 15,
                hr_offset = 8192.0,
                device_type = 0,
                calib_path = CALIB_FILE.encode('utf-8')
            )
            if lib.pipeline_init(ctypes.byref(cfg)) == 0:
                err = lib.pipeline_clear_calibration()
                lib.pipeline_destroy()
                if err == 0:
                    print("[OK] 内存校正状态已重置。")
                else:
                    err_desc = ERROR_MAP.get(err, "未知错误")
                    print(f"[错误] 重置失败，错误码：{err} ({err_desc})")
            else:
                print("[错误] 管道初始化失败，无法重置。")
            continue

        # 处理文件路径
        # 去掉路径左右可能的引号
        file_path = prompt.strip('"').strip("'")
        if not os.path.exists(file_path):
            print(f"[错误] 文件不存在: {file_path}")
            continue

        wave, gears = read_bcg_data(file_path)
        if wave is None or len(wave) == 0:
            print("[错误] 无法读取有效数据。")
            continue

        # 初始化管道
        cfg = FusionConfig(
            dll_path = HR_DLL.encode('utf-8'),
            table_path = TABLE_PATH.encode('utf-8'),
            sampling_rate = 64,
            hr_interval_sec = 2,
            bp_interval_sec = 15,
            hr_offset = 8192.0,
            device_type = 0,
            calib_path = CALIB_FILE.encode('utf-8')
        )
        
        init_err = lib.pipeline_init(ctypes.byref(cfg))
        if init_err != 0:
            err_desc = ERROR_MAP.get(init_err, "未知错误")
            print(f"[错误] 管道初始化失败，错误码：{init_err} ({err_desc})")
            continue

        print(f"[OK] 开始处理数据 ({len(wave)} 点)...")
        
        res = FusionResult()
        last_valid_result = None
        
        for w, g in zip(wave, gears):
            triggered = lib.pipeline_push_sample(ctypes.c_double(w), ctypes.c_int(g), ctypes.byref(res))
            if triggered:
                if res.error_code != 0:
                    err_desc = ERROR_MAP.get(res.error_code, "未知错误")
                    print(f"[异常终止] 遇到错误码 {res.error_code} ({err_desc}): {res.message.decode('utf-8', 'ignore')}")
                    # 由于是严重错误，或者过滤，这里仅打印
                elif res.bp_success:
                    last_valid_result = (res.systolic, res.diastolic, res.heart_rate, res.quality_score)
        
        if last_valid_result:
            sp, dp, hr, qs = last_valid_result
            print(f"\n>>> 预测完成 <<<")
            print(f"    心率: {hr:.1f} BPM")
            print(f"    最终输出血压: {sp} / {dp} mmHg")
            print(f"    质量分数: {qs:.2f}")
            
            calib_input = input("\n请输入真实校正值 (格式 如 130-80，直接回车跳过): ").strip()
            if calib_input and '-' in calib_input:
                try:
                    tsp, tdp = map(int, calib_input.split('-'))
                    err = lib.pipeline_apply_user_calibration(tsp, tdp)
                    if err != 0:
                        err_desc = ERROR_MAP.get(err, "未知错误")
                        print(f"[错误] 校正过程发生错误，错误码：{err} ({err_desc})")
                except ValueError:
                    print("[错误] 格式不正确，校正取消。")
        else:
            print("\n[提示] 数据长度不足或信号质量太差，未产生有效预测结果。")

        lib.pipeline_destroy()

if __name__ == "__main__":
    main()
