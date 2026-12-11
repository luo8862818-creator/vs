#!/usr/bin/env python3
"""
一键脚本：启动 Mock -> 等待可用 -> 运行 pytest -> 生成 Allure -> 打开报告
"""
import subprocess
import time
import webbrowser
import os
import signal
import sys
import requests

def start_mock():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)
    python_exe = sys.executable
    proc = subprocess.Popen([python_exe, "mock_server.py"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return proc

def wait_health(url="http://127.0.0.1:5000/health", timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                print("✅ Mock Server 已就绪")
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False

def run_all():
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)

    print("🚀 启动 Mock Server ...")
    mock_proc = start_mock()

    try:
        print("⏳ 等待 Mock Server 就绪 ...")
        ok = wait_health()
        if not ok:
            print("❌ Mock Server 未在指定时间内就绪，请检查日志。")
            # 打印一些 stdout 帮助排查
            try:
                out = mock_proc.stdout.read()
                print("---- Mock Server 输出（捕获） ----")
                print(out)
            except Exception:
                pass
            raise SystemExit(1)

        print("▶ 开始执行 pytest 测试 ...")
        # -s 保持输出可见，--alluredir 指定结果目录
        rc = os.system("pytest --alluredir=allure-results --clean-alluredir -s -v")
        if rc != 0:
            print(f"pytest 返回非零退出码: {rc}")

        print("📊 生成 Allure 报告 ...")
        os.system("allure generate allure-results -o allure-report --clean")
        report_index = os.path.join(os.getcwd(), "allure-report", "index.html")
        if os.path.exists(report_index):
            print("🌐 打开 Allure 报告 ...")
            webbrowser.open(report_index)
        else:
            print("⚠️ 未找到生成的 Allure 报告。")
    finally:
        print("🧹 停止 Mock Server ...")
        try:
            # 先尝试优雅终止
            mock_proc.terminate()
            mock_proc.wait(timeout=3)
        except Exception:
            mock_proc.kill()
        print("✅ 测试流程结束。")

if __name__ == "__main__":
    run_all()
