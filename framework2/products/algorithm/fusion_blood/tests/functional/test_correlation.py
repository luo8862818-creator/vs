import os
import sys
import re
import numpy as np
from scipy.stats import pearsonr

# 路径设置
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

# 导入函数
from commons import (
    generate_calibration_bussiness,
    clear_calibration_bussiness,
    get_simple_value_business
)

# ===================== 配置 =====================
TEST_FOLDER = r"D:\My_test\fusion_blood\datas\original_datas\testdata"
CALIB_FILE = r"d:\My_test\fusion_blood\commons\bussiness_action\user_calibration.dat"
CORRELATION_THRESHOLD = 0.8
# ===============================================

def get_true_value_from_filename(filename):
    match = re.search(r'(\d+)-(\d+)\.txt', filename)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None

def find_calib_file(folder):
    for f in os.listdir(folder):
        if f.startswith("standard-") and f.endswith(".txt"):
            return os.path.join(folder, f), f
    return None, None

def find_test_files(folder):
    files = []
    for f in os.listdir(folder):
        if f.startswith("gain1-") and f.endswith(".txt"):
            files.append(os.path.join(folder, f))
    return files

def main():
    print("===== 相关性测试（校正前 vs 校正后） =====")
    print(f"测试文件夹：{TEST_FOLDER}\n")

    calib_path, calib_name = find_calib_file(TEST_FOLDER)
    if not calib_path:
        print("❌ 未找到 standard-xxx.txt")
        return
    true_sp_calib, true_dp_calib = get_true_value_from_filename(calib_name)
    print(f"✅ 使用校正文件：{calib_name} (真实值 SP={true_sp_calib})")

    print("\n[步骤1] 清除历史校正...")
    clear_calibration_bussiness()

    print("[步骤2] 生成新校正配置...")
    err = generate_calibration_bussiness(calib_path, true_sp_calib, true_dp_calib)
    if err not in (None, 0):
        print("❌ 校正生成失败")
        return
    print("✅ 校正生成完成")

    test_files = find_test_files(TEST_FOLDER)
    print(f"\n✅ 找到 {len(test_files)} 个测试用例，开始预测...\n")

    true_list = []
    pred_list = []
    file_names = []

    for file_path in test_files:
        file_name = os.path.basename(file_path)
        true_sp, _ = get_true_value_from_filename(file_name)
        if not true_sp:
            continue

        predict_sp_list = get_simple_value_business(file_path)

        if not predict_sp_list:
            print(f"⚠️ {file_name} 无预测值")
            continue

        final_sp = predict_sp_list[-1]
        true_list.append(true_sp)
        pred_list.append(final_sp)
        file_names.append(file_name)
        print(f"📄 {file_name} | 真实SP={true_sp} | 预测SP={final_sp}")

    print("\n" + "="*50)
    print("📊 测试结果表格")
    print("="*50)
    print(f"{'文件名':<20} {'真实值':<8} {'校正后预测':<8}")
    print("-" * 40)
    for f, t, p in zip(file_names, true_list, pred_list):
        print(f"{f:<20} {t:<8} {p:<8}")

    if len(true_list) >= 2:
        corr, p_val = pearsonr(true_list, pred_list)
        corr = abs(corr)
        print(f"\n🎯 相关系数：{corr:.2%}")
        print(f"要求 ≥ {CORRELATION_THRESHOLD:.2%}")

        if corr >= CORRELATION_THRESHOLD:
            print("\n✅ ✅ ✅ 相关性测试通过！")
        else:
            print("\n❌ 测试不通过")

if __name__ == "__main__":
    main()