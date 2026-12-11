#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess
import time
import os
import signal
import sys

def run_all():
    print("="*60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("="*60)

    # 启动 Mock Server
    print("🚀 启动 Mock Server ...")
    mock_process = subprocess.Popen(
        [sys.executable, "mock_server/server.py"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    time.sleep(2)
    print("✅ Mock Server 已就绪。")

    # 执行 pytest 测试
    print("▶ 开始执行 pytest 测试 ...")
    pytest_cmd = f"pytest -s -q --alluredir=./allure-results"
    subprocess.run(pytest_cmd, shell=True, check=False)

    # 生成 Allure 报告
    print("▶ 生成 Allure 报告 ...")
    allure_cmd = f"allure generate ./allure-results -o ./allure-report --clean"
    subprocess.run(allure_cmd, shell=True, check=False)

    # 打开 Allure 报告
    print("▶ 打开 Allure 报告 ...")
    subprocess.run("allure open ./allure-report", shell=True)

    # 结束 mock server
    mock_process.terminate()
    print("🧹 Mock Server 已关闭。")

if __name__ == "__main__":
    run_all()
