#!/usr/bin/env python3
"""
🏥 医疗接口自动化测试 - 一键执行脚本
集成：Mock Server + Pytest + Allure 报告
"""
import subprocess
import time
import os
import signal
import sys

# ============ 配置区 ============
# Allure 可执行文件路径（Windows下需要写绝对路径）
ALLURE_PATH = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"
MOCK_PATH = os.path.join(os.path.dirname(__file__), 'mock_server', 'mock_server.py')
REPORT_DIR = os.path.join(os.path.dirname(__file__), 'report')
# ===============================


def start_mock_server():
    print("🚀 启动 Mock Server ...")
    proc = subprocess.Popen([sys.executable, MOCK_PATH], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    # 等待Mock Server启动
    for i in range(10):
        time.sleep(0.5)
        # 检查端口是否就绪（简单版）
        try:
            import socket
            with socket.create_connection(("127.0.0.1", 5000), timeout=1):
                print("✅ Mock Server 已就绪。")
                return proc
        except OSError:
            continue
    print("⚠️ 警告：Mock Server 可能未成功启动。")
    return proc


def stop_mock_server(proc):
    print("🛑 停止 Mock Server ...")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def run_pytest():
    print("▶ 开始执行 pytest 测试 ...")
    allure_raw_dir = os.path.join(REPORT_DIR, "allure_raw")
    os.makedirs(allure_raw_dir, exist_ok=True)
    subprocess.run(["pytest", "tests", "--alluredir", allure_raw_dir, "-s", "-v"], check=True)


def generate_allure_report():
    print("📊 生成 Allure 报告 ...")
    allure_raw = os.path.join(REPORT_DIR, "allure_raw")
    allure_html = os.path.join(REPORT_DIR, "allure_html")
    os.makedirs(allure_html, exist_ok=True)

    # ✅ 使用绝对路径执行 allure.bat
    subprocess.run([ALLURE_PATH, "generate", allure_raw, "-o", allure_html, "--clean"], check=True)
    print(f"✅ 报告已生成: {allure_html}")


def main():
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)

    mock_proc = start_mock_server()
    try:
        run_pytest()
        generate_allure_report()
    finally:
        stop_mock_server(mock_proc)


if __name__ == "__main__":
    main()
