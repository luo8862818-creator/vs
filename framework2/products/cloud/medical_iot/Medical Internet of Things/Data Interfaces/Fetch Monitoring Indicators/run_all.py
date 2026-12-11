#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键运行：启动 Mock Server -> 执行测试 -> 生成 Allure 报告
"""
import subprocess
import time
import os
import signal
import sys

def run_command(cmd, wait=True):
    process = subprocess.Popen(cmd, shell=True)
    if wait:
        process.wait()
    return process

def main():
    print("🏥 医疗接口自动化测试 - getMonitorTargetList")
    print("🚀 启动 Mock Server ...")

    mock_process = subprocess.Popen(["python", "mock_server.py"])
    time.sleep(2)

    print("✅ Mock Server 启动成功！开始执行测试...\n")
    os.makedirs("report", exist_ok=True)
    run_command("pytest -s -q --alluredir=report/allure_results")

    print("▶ 生成 Allure 报告 ...")
    run_command("allure generate report/allure_results -o report/allure_report --clean")

    print("\n✅ 测试完成！打开报告：")
    print("allure open report/allure_report")

    # 杀掉 Mock 进程
    if mock_process:
        os.kill(mock_process.pid, signal.SIGTERM)

if __name__ == "__main__":
    main()
