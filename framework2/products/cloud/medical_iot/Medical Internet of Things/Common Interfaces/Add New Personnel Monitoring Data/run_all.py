#!/usr/bin/env python3
"""
🏥 医疗接口自动化测试 - 一键执行脚本（Windows 修正版）
"""
import subprocess
import time
import threading
import webbrowser
import os
import shutil
import sys

def find_allure_cmd():
    """自动检测 allure 命令路径"""
    allure_path = shutil.which("allure")
    if allure_path:
        return allure_path

    # 尝试常见安装路径（根据你的实际目录修改）
    possible_paths = [
        r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat",
        r"D:\app\allure-2.35.1\bin\allure.bat",
        r"C:\Program Files\allure\bin\allure.bat"
    ]
    for p in possible_paths:
        if os.path.exists(p):
            return p

    print("❌ 未找到 Allure，请检查是否已安装并配置环境变量。")
    print("👉 解决方案示例：")
    print("   1. 将 allure 加入系统 PATH")
    print("   2. 或修改 run_all.py 中的 possible_paths 为实际路径")
    sys.exit(1)


def run_mock_server():
    subprocess.call(["python", "mock_server/mock_server.py"], shell=True)


def run_tests():
    time.sleep(3)  # 等待 Mock Server 启动
    print("▶ 开始执行 pytest 测试 ...")
    subprocess.call(["pytest", "tests", "--alluredir=./report/allure-results", "-s"], shell=True)

    allure_cmd = find_allure_cmd()
    print(f"✅ 使用 Allure 路径: {allure_cmd}")

    # 生成报告
    subprocess.call([allure_cmd, "generate", "./report/allure-results", "-o", "./report/allure-report", "--clean"], shell=True)
    print("📊 Allure 报告已生成！正在打开浏览器 ...")

    webbrowser.open("report/allure-report/index.html")


if __name__ == "__main__":
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)
    print("🚀 启动 Mock Server ...")

    # 在后台启动 MockServer
    server_thread = threading.Thread(target=run_mock_server, daemon=True)
    server_thread.start()

    run_tests()
