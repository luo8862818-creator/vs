#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键运行所有 YAML 测试用例并生成 Allure 报告
"""

import subprocess
import sys
import os
from pathlib import Path
import shutil

ROOT_DIR = Path(__file__).parent
PYTEST = r"D:\anaconda3\envs\label_test\python.exe"
ALLURE_CMD = r"C:\allure\allure-2.33.0\bin\allure.bat"
ALLURE_RESULTS = ROOT_DIR / "allure-results"
ALLURE_REPORT = ROOT_DIR / "allure-report"

EXCLUDE_FILES = []


def cleanup_results():
    """清理旧的测试结果"""
    if ALLURE_RESULTS.exists():
        shutil.rmtree(ALLURE_RESULTS)
    if ALLURE_REPORT.exists():
        shutil.rmtree(ALLURE_REPORT)
    ALLURE_RESULTS.mkdir(exist_ok=True)


def find_yaml_files():
    """发现所有 YAML 测试文件"""
    yaml_files = sorted(ROOT_DIR.glob("test_*.yaml"))
    return [str(f) for f in yaml_files if f.name not in EXCLUDE_FILES]


def run_all_tests(yaml_files):
    """运行所有 YAML 测试"""
    print(f"\n{'=' * 80}")
    print(f"运行 {len(yaml_files)} 个 YAML 测试用例")
    print(f"{'=' * 80}\n")

    for f in yaml_files:
        print(f"  - {Path(f).name}")
    print()

    cmd = [
        PYTEST, "-m", "pytest",
        *yaml_files,
        "-v", "-s",
        "--tb=short",
        f"--rootdir={ROOT_DIR}",
        f"--alluredir={ALLURE_RESULTS}"
    ]

    result = subprocess.run(cmd, cwd=str(ROOT_DIR))
    return result.returncode


def generate_allure_report():
    """生成 Allure 报告"""
    if not list(ALLURE_RESULTS.glob("*.json")):
        print("没有测试结果，跳过报告生成")
        return 1

    print(f"\n{'=' * 80}")
    print("生成 Allure 报告")
    print(f"{'=' * 80}\n")

    cmd = [
        ALLURE_CMD, "generate",
        str(ALLURE_RESULTS),
        "-o", str(ALLURE_REPORT),
        "--clean"
    ]

    result = subprocess.run(cmd, cwd=str(ROOT_DIR))

    if result.returncode == 0:
        print(f"\n报告已生成: {ALLURE_REPORT}")
        open_cmd = [ALLURE_CMD, "open", str(ALLURE_REPORT)]
        subprocess.Popen(open_cmd, cwd=str(ROOT_DIR))
        print("正在浏览器中打开报告...")
    else:
        print("Allure 报告生成失败")

    return result.returncode


def main():
    cleanup_results()

    yaml_files = find_yaml_files()
    if not yaml_files:
        print("未找到 YAML 测试文件")
        return

    ret = run_all_tests(yaml_files)
    generate_allure_report()

    print(f"\n{'=' * 80}")
    if ret == 0:
        print("全部测试通过!")
    else:
        print("部分测试失败，请查看 Allure 报告了解详情")
    print(f"{'=' * 80}")


if __name__ == "__main__":
    main()