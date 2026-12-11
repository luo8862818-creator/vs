#!/usr/bin/env python3
import subprocess
import time
import os
import sys
import shutil

BASE = os.path.dirname(__file__)
SERVER_CMD = [sys.executable, os.path.join(BASE, "mock_server", "app.py")]
env = os.environ.copy()
env.setdefault("MOCK_HOST", "127.0.0.1")
env.setdefault("MOCK_PORT", "5000")
env.setdefault("MOCK_BASE_URL", "http://127.0.0.1:5000")

def wait_for_server(url, timeout=10):
    """等待 mock server 就绪"""
    import requests
    for i in range(int(timeout * 2)):
        try:
            resp = requests.post(url, timeout=1)
            if resp.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False

def run_all():
    print("🚀 启动 mock server...")
    server = subprocess.Popen(SERVER_CMD, env=env)
    try:
        url = env["MOCK_BASE_URL"] + "/vs/show/get-alarm-count"
        if wait_for_server(url):
            print("✅ mock server 已就绪")
        else:
            print("❌ 无法连接到 mock server，退出")
            server.terminate()
            server.wait()
            sys.exit(2)

        results_dir = os.path.join(BASE, "allure-results")
        if os.path.exists(results_dir):
            shutil.rmtree(results_dir)

        pytest_cmd = [
            sys.executable, "-m", "pytest",
            os.path.join(BASE, "tests"),
            "--maxfail=1", "--disable-warnings",
            f"--alluredir={results_dir}"
        ]
        print("▶ 运行测试：", " ".join(pytest_cmd))
        rc = subprocess.call(pytest_cmd, env=env)
        print("pytest 返回码:", rc)

        report_dir = os.path.join(BASE, "allure-report")
        if shutil.which("allure"):
            gen_cmd = f'allure generate "{results_dir}" -o "{report_dir}" --clean'
            print("📊 生成 Allure 报告: ", gen_cmd)
            # Windows 需要 shell=True 让系统去解析 allure.bat
            subprocess.call(gen_cmd, shell=True)
            print("✅ 报告已生成在:", report_dir)
            print("👉 你可以运行: allure open allure-report")
        else:
            print("⚠️ 未找到 `allure` 命令行工具。测试结果保存在:", results_dir)
    finally:
        print("🛑 停止 mock server...")
        try:
            server.terminate()
            server.wait(timeout=5)
        except Exception:
            server.kill()

if __name__ == "__main__":
    run_all()
