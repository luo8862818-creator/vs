#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键执行脚本：启动Mock Server + 执行pytest测试 + 生成Allure报告
"""
import subprocess
import time
import os
import signal
import sys

def run_mock_server():
    print("🚀 启动 Mock Server ...")
    return subprocess.Popen([sys.executable, "mock_server/mock_server.py"])

def run_tests():
    print("▶ 开始执行 pytest 测试 ...")
    os.system("pytest tests/test_upload_history.py --alluredir=./allure-results -s")

def generate_allure_report():
    print("📊 生成 Allure 报告 ...")
    os.system("allure generate ./allure-results -o ./allure-report --clean")
    print("✅ Allure 报告已生成：./allure-report")

if __name__ == "__main__":
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)

    mock = run_mock_server()
    time.sleep(2)  # 等待Mock Server启动

    try:
        run_tests()
        generate_allure_report()
    finally:
        print("🧹 关闭 Mock Server ...")
        os.kill(mock.pid, signal.SIGTERM)
