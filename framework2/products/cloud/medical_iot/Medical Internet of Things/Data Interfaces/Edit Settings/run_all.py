#!/usr/bin/env python3
"""
🏥 医疗接口自动化测试 - 一键执行脚本
"""
import os
import subprocess
import time
import signal
import sys
import platform

def run_mock_server():
    print("🚀 启动 Mock Server ...")
    process = subprocess.Popen(
        [sys.executable, "mock_server/mock_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(2)  # 等待服务器启动
    return process

def run_pytest():
    print("▶ 开始执行 pytest 测试 ...")
    os.system("pytest tests/ --alluredir=./reports/temp --clean-alluredir -s -v")

def generate_allure_report():
    print("📊 生成 Allure 报告 ...")
    os.system("allure generate ./reports/temp -o ./reports/html --clean")
    print("✅ 报告生成完成！")
    print("📂 报告路径: ./reports/html")
    if platform.system() == "Windows":
        os.system("start ./reports/html/index.html")
    else:
        os.system("open ./reports/html/index.html")

if __name__ == "__main__":
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)

    mock_process = run_mock_server()

    try:
        run_pytest()
        generate_allure_report()
    finally:
        print("🛑 停止 Mock Server ...")
        if mock_process:
            mock_process.terminate()
            try:
                mock_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                mock_process.kill()
        print("✅ 所有流程已结束。")
