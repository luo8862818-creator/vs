import subprocess
import time
import requests
import os
import signal

def wait_for_server(url, timeout=10):
    """等待 mock server 启动"""
    for _ in range(timeout):
        try:
            r = requests.get(url)
            if r.status_code == 200:
                print("✅ Mock server 已就绪")
                return True
        except:
            pass
        time.sleep(1)
    raise TimeoutError("❌ Mock server 启动超时")

if __name__ == "__main__":
    print("🚀 启动 Mock Server ...")
    mock_process = subprocess.Popen(
        ["python", "mock_server/app.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:
        wait_for_server("http://127.0.0.1:8899/health")
        print("▶ 开始执行 pytest 测试 ...")
        os.system("pytest -s -q --alluredir=./report/allure-results")

        print("▶ 生成 Allure 报告 ...")
        os.system("allure generate ./report/allure-results -o ./report/allure-report --clean")

        print("✅ 测试完成！报告目录: ./report/allure-report")

    finally:
        print("🛑 关闭 Mock Server ...")
        mock_process.terminate()
        try:
            mock_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.kill(mock_process.pid, signal.SIGKILL)
