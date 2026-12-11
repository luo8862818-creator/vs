import os
import sys
import re

# 基础路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)
os.chdir(project_root)

from commons import (
    generate_calibration_bussiness,
    clear_calibration_bussiness,
    get_simple_value_business
)

# ====================== 配置 ======================
TEST_FOLDER = r"D:\My_test\fusion_blood\datas\original_datas\testdata"
ERROR_THRESHOLD = 10
PASS_RATIO = 0.8
# ====================================================

def get_true_value_from_filename(filename):
    """
    自动从文件名提取真实血压
    支持：standard-147-77.txt 、 gain1-147-77.txt
    返回：true_sp, true_dp
    """
    match = re.search(r'(\d+)-(\d+)\.txt', filename)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None

def find_calib_file(folder):
    """找到 standard-xxx.txt 校正文件"""
    for f in os.listdir(folder):
        if f.startswith("standard-") and f.endswith(".txt"):
            return os.path.join(folder, f), f
    return None, None

def find_test_files(folder):
    """找到所有 gain1-xxx.txt 测试文件"""
    files = []
    for f in os.listdir(folder):
        if f.startswith("gain1-") and f.endswith(".txt"):
            files.append((os.path.join(folder, f), f))
    return files

def main():
    print("===== 全自动血压校正 + 预测测试 =====")
    print(f"测试文件夹：{TEST_FOLDER}\n")

    # 1. 自动找校正文件
    calib_path, calib_name = find_calib_file(TEST_FOLDER)
    if not calib_path:
        print("❌ 未找到 standard-xxx.txt 校正文件")
        return

    true_sp_calib, true_dp_calib = get_true_value_from_filename(calib_name)
    print(f"✅ 找到校正文件：{calib_name}")
    print(f"✅ 校正文件真实值：SP={true_sp_calib}, DP={true_dp_calib}\n")

    # 2. 清除旧校正
    print("[步骤1] 清除旧校正...")
    clear_calibration_bussiness()

    # 3. 生成校正
    print("[步骤2] 生成校正文件...")
    err = generate_calibration_bussiness(calib_path, true_sp_calib, true_dp_calib)
    if err not in (None, 0):
        print(f"❌ 校正生成失败：{err}")
        return

    # 4. 获取所有测试文件
    test_files = find_test_files(TEST_FOLDER)
    if not test_files:
        print("❌ 未找到 gain1-xxx.txt 测试文件")
        return

    print(f"\n[步骤3] 找到 {len(test_files)} 个测试文件，开始预测...\n")

    # 5. 批量预测 + 对比
    all_predict = []
    all_true = []

    for file_path, file_name in test_files:
        true_sp, _ = get_true_value_from_filename(file_name)
        if not true_sp:
            continue

        print(f"\n--- 正在测试：{file_name} | 真实SP={true_sp} ---")
        predict_sp_list = get_simple_value_business(file_path)

        if not predict_sp_list:
            print("❌ 未获取到预测值")
            continue

        # 取最后一个预测值（最稳定）
        final_sp = predict_sp_list[-1]
        error = abs(final_sp - true_sp)

        print(f"✅ 校正后预测SP：{final_sp}")
        print(f"✅ 绝对误差：{error}")

        all_predict.append(final_sp)
        all_true.append(true_sp)

    # 6. 输出总报告
    print("\n" + "="*50)
    print("                测试总报告")
    print("="*50)

    total = len(all_predict)
    valid = sum(1 for p, t in zip(all_predict, all_true) if abs(p - t) <= ERROR_THRESHOLD)
    pass_rate = valid / total if total > 0 else 0

    print(f"总测试文件数：{total}")
    print(f"误差 ≤ {ERROR_THRESHOLD} 的数量：{valid}")
    print(f"通过率：{pass_rate:.2%}")
    print(f"预期通过率：≥ {PASS_RATIO:.2%}")

    if pass_rate >= PASS_RATIO:
        print("\n✅ ✅ ✅ 全部测试通过！")
    else:
        print("\n❌ ❌ ❌ 测试未通过")

if __name__ == "__main__":
    main()