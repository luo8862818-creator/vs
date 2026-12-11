#!/usr/bin/env python3
"""
一键启动 Mock 服务 + 测试 + 生成 Allure 报告
"""
import subprocess
import time
import os
import signal
import sys

ROOT_DIR = os.path.dirname(__file__)
MOCK_PATH = os.path.join(ROOT_DIR, "mock_server.py")


def run_mock_server():
    print("🚀 启动 Mock Server ...")
    proc = subprocess.Popen([sys.executable, MOCK_PATH], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(2)
    return proc


def run_tests():
    print("▶ 执行 pytest 测试 ...")
    allure_dir = os.path.join(ROOT_DIR, "allure-results")
    subprocess.run(["pytest", "-s", "--alluredir", allure_dir, "tests"], check=True)
    print("✅ 测试完成。")


def generate_allure_report():
    print("🧾 生成 Allure 报告 ...")
    allure_dir = os.path.join(ROOT_DIR, "allure-results")
    report_dir = os.path.join(ROOT_DIR, "allure-report")

    # ✅ 指定你本机 Allure CLI 的绝对路径
    allure_path = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"

    if not os.path.exists(allure_path):
        print(f"⚠️ 未找到 Allure CLI，请检查路径是否正确：{allure_path}")
        return

    try:
        subprocess.run([allure_path, "generate", allure_dir, "-o", report_dir, "--clean"], check=True)
        print(f"📊 报告生成成功：{report_dir}")
        print("👉 你可以用以下命令打开报告：")
        print(f"allure open \"{report_dir}\"")
    except subprocess.CalledProcessError as e:
        print("❌ 生成 Allure 报告时出错：", e)


if __name__ == "__main__":
    mock_proc = None
    try:
        mock_proc = run_mock_server()
        run_tests()
        generate_allure_report()
    except Exception as e:
        print("❌ 出错:", e)
    finally:
        if mock_proc:
            print("🛑 关闭 Mock Server ...")
            os.kill(mock_proc.pid, signal.SIGTERM)
        print("✅ 所有流程结束。")
