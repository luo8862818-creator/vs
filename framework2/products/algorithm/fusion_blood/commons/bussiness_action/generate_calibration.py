"""
1.调用PipelineErrorCode pipeline_apply_user_calibration(int true_sp, int true_dp);第一次生成校正文件的业务

算法实例化->初始化管道->读取数据->获取校正文件->销毁管道
"""
import os
import sys

from commons import FusionAPI, ConfigLoader, FusionConfig, DataHandler, FusionResult, PIPELINE_OK, PIPELINE_ERR_NULL_POINTER, PIPELINE_ERR_INVALID_PARAM, PIPELINE_ERR_DLL_LOAD_FAILED, PIPELINE_ERR_DLL_SYMBOL_MISSING, PIPELINE_ERR_TABLE_LOAD_FAILED, PIPELINE_ERR_MEM_ALLOC_FAILED, PIPELINE_ERR_NOT_INITIALIZED, PIPELINE_ERR_JPEAK_EXTRACTION_FAILED, PIPELINE_ERR_PREDICTION_FAILED, PIPELINE_ERR_FILE_IO_FAILED, PIPELINE_ERR_HR_NOT_STABLE, PIPELINE_ERR_OUT_OF_RANGE, PIPELINE_ERR_MALICIOUS_LENGTH


########################################################
FUSION_DLL= r"D:\My_test\fusion_blood\libs\fusion_pipeline.dll"
HR_DLL= r"D:\My_test\fusion_blood\libs\libvs_bcg_alg_v1_1_9_20251208_for_test.dll"
TABLE_PATH = r"D:\My_test\fusion_blood\datas\original_datas\curve_data.txt"
CALIB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_calibration.dat")
########################################################

def generate_calibration_bussiness(file_path: str, true_sp: int, true_dp: int) -> int:
    """
    首次生成校正文件业务
    """
    
    try:
        lib = FusionAPI(FUSION_DLL)

    except Exception as e:
        print(f"DLL加载异常: {e}")
        return
    
    wave, gears = DataHandler.read_bcg_data(file_path)
    if wave is None or len(wave) == 0:
        print("[错误] 无法读取有效数据。")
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
        print(f"错误码：{init_err}")
        return  

    res = FusionResult()
    has_valid = False

    for w, g in zip(wave, gears):
        triggered = lib.push_sample(w, g, res)
        if triggered and res.bp_success:
            has_valid = True

    if not has_valid:
        lib.destroy()
        return

    # 应用校正
    apply_err = lib.apply_calibration(true_sp, true_dp)

    # 销毁
    lib.destroy()
    return apply_err

