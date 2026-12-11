import os

from commons import FusionAPI, FusionConfig, FusionResult, PIPELINE_OK

########################################################
FUSION_DLL= r"D:\My_test\fusion_blood\libs\fusion_pipeline.dll"
HR_DLL= r"D:\My_test\fusion_blood\libs\libvs_bcg_alg_v1_1_9_20251208_for_test.dll"
TABLE_PATH = r"D:\My_test\fusion_blood\datas\original_datas\curve_data.txt"
CALIB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_calibration.dat")
########################################################

def get_simple_value_business(test_file):
    TEST_DATA_FILE = test_file
    try:
        lib = FusionAPI(FUSION_DLL)
    except:
        return []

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

    if lib.init(cfg) != PIPELINE_OK:
        lib.destroy()
        return []

    predict_sp_list = []
    res = FusionResult()

    try:
        with open(TEST_DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                cols = line.strip().split()
                if not cols:
                    continue
                try:
                    wave_val = float(cols[0])
                    gear_val = int(cols[1]) if len(cols) > 1 else 4
                    triggered = lib.push_sample(wave_val, gear_val, res)
                    if triggered and res.bp_success:
                        predict_sp_list.append(res.systolic)
                except:
                    continue
    except:
        pass

    lib.destroy()
    return predict_sp_list