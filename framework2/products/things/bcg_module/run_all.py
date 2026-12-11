#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键运行所有 BCG YAML 测试用例
"""

import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).parent
PYTEST = r"D:\anaconda3\envs\label_test\python.exe"

YAML_FILES = [
    "tests/test_command_validation.yaml",
    "tests/test_advert_interval.yaml",
    "tests/test_bcg_sleep.yaml",
    "tests/test_change_mac.yaml",
    "tests/test_factory_reset.yaml",
    "tests/test_location_broadcast.yaml",
    "tests/test_read_data.yaml",
    "tests/test_sync_time.yaml",
    "tests/test_tx_power.yaml",
]


def run_all():
    print(f"\n{'=' * 80}")
    print(f"BCG 自动化测试 - 共 {len(YAML_FILES)} 个用例")
    print(f"{'=' * 80}\n")

    passed = 0
    failed = []

    for yaml_file in YAML_FILES:
        name = Path(yaml_file).stem
        print(f"\n{'─' * 80}")
        print(f"▶ {name}")
        print(f"{'─' * 80}")

        cmd = [PYTEST, "-m", "pytest", yaml_file, "-v", "-s", "--tb=short", f"--rootdir={ROOT_DIR}"]
        result = subprocess.run(cmd, cwd=str(ROOT_DIR))

        if result.returncode == 0:
            passed += 1
            print(f"✅ {name} PASSED")
        else:
            failed.append(name)
            print(f"❌ {name} FAILED")

    print(f"\n{'=' * 80}")
    print(f"结果: {passed}/{len(YAML_FILES)} 通过")
    if failed:
        print(f"失败: {', '.join(failed)}")
    print(f"{'=' * 80}")


if __name__ == "__main__":
    run_all()