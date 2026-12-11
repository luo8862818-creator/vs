"""
0.调用PipelineErrorCode pipeline_clear_calibration(void);清除校正文件
"""
import sys
import os


from commons import FusionAPI, FusionConfig, FusionResult, ConfigLoader, PIPELINE_OK, PIPELINE_ERR_NULL_POINTER, PIPELINE_ERR_INVALID_PARAM, PIPELINE_ERR_DLL_LOAD_FAILED, PIPELINE_ERR_DLL_SYMBOL_MISSING, PIPELINE_ERR_TABLE_LOAD_FAILED, PIPELINE_ERR_MEM_ALLOC_FAILED, PIPELINE_ERR_NOT_INITIALIZED, PIPELINE_ERR_JPEAK_EXTRACTION_FAILED, PIPELINE_ERR_PREDICTION_FAILED, PIPELINE_ERR_FILE_IO_FAILED, PIPELINE_ERR_HR_NOT_STABLE, PIPELINE_ERR_OUT_OF_RANGE, PIPELINE_ERR_MALICIOUS_LENGTH

########################################################
FUSION_DLL= r"D:\My_test\fusion_blood\libs\fusion_pipeline.dll"
HR_DLL= r"D:\My_test\fusion_blood\libs\libvs_bcg_alg_v1_1_9_20251208_for_test.dll"
TABLE_PATH = r"D:\My_test\fusion_blood\datas\original_datas\curve_data.txt"
CALIB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_calibration.dat")
########################################################

def clear_calibration_bussiness() -> int:
    """
    清除校正业务
    返回：PipelineErrorCode
    """
    try:
        lib = FusionAPI(FUSION_DLL)

    except Exception as e:
        print(f"DLL加载异常: {e}")
        return

    cfg = FusionConfig(
        dll_path=HR_DLL.encode('utf-8'),
        table_path=TABLE_PATH.encode('utf-8'),
        sampling_rate=64,
        hr_interval_sec=2,
        bp_interval_sec=15,
        hr_offset=8192.0,
        device_type=0,
        calib_path=CALIB_FILE.encode('utf-8')
    )
    
    init_err = lib.init(cfg)
    if init_err != PIPELINE_OK:
        print(f"[错误] 管道初始化失败，错误码：{init_err}")
        return
    print("[成功] 管道初始化完成\n")

    clear_err = lib.clear_calibration()
    if clear_err != PIPELINE_OK:
        print(f"错误码：{clear_err}")
        return

    lib.destroy()
    return clear_err


