# run_all.py
import subprocess
import sys
import os
import time
import requests

PROJECT_ROOT = os.path.dirname(__file__)
MOCK_APP = "mock_server.app:app"
UVICORN_HOST = "127.0.0.1"
UVICORN_PORT = 8000
BASE_URL = f"http://{UVICORN_HOST}:{UVICORN_PORT}"
HEALTH = f"{BASE_URL}/health"

ALLURE_RESULTS_DIR = os.path.join(PROJECT_ROOT, "allure-results")
ALLURE_REPORT_DIR = os.path.join(PROJECT_ROOT, "allure-report")

def start_mock_server():
    print("Starting mock server (uvicorn)...")
    cmd = [
        sys.executable, "-m", "uvicorn",
        MOCK_APP,
        "--host", UVICORN_HOST,
        "--port", str(UVICORN_PORT),
        "--log-level", "info",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return proc

def wait_for_health(timeout=15):
    start = time.time()
    while True:
        try:
            r = requests.get(HEALTH, timeout=1)
            if r.status_code == 200:
                print("Mock server healthy.")
                return True
        except Exception:
            pass
        if time.time() - start > timeout:
            return False
        time.sleep(0.5)

def run_pytest():
    print("Running pytest and saving allure results to", ALLURE_RESULTS_DIR)
    if os.path.exists(ALLURE_RESULTS_DIR):
        import shutil
        shutil.rmtree(ALLURE_RESULTS_DIR)
    os.makedirs(ALLURE_RESULTS_DIR, exist_ok=True)

    env = os.environ.copy()
    env["MOCK_SERVER_URL"] = BASE_URL
    cmd = [sys.executable, "-m", "pytest", "-q", f"--alluredir={ALLURE_RESULTS_DIR}"]
    res = subprocess.run(cmd, env=env)
    return res.returncode

def generate_allure_report():
    print("Generating Allure report into", ALLURE_REPORT_DIR)
    if os.path.exists(ALLURE_REPORT_DIR):
        import shutil
        shutil.rmtree(ALLURE_REPORT_DIR)

    cmd = f'allure generate "{ALLURE_RESULTS_DIR}" -o "{ALLURE_REPORT_DIR}" --clean'
    try:
        res = subprocess.run(cmd, shell=True)  # Windows 运行 allure.bat 需要 shell=True
        return res.returncode
    except FileNotFoundError:
        print("⚠️ 未找到 allure，请确认已安装并加入 PATH。")
        return 1

def open_allure_report():
    """自动用浏览器打开报告"""
    cmd = f'allure open "{ALLURE_REPORT_DIR}"'
    try:
        subprocess.Popen(cmd, shell=True)
    except Exception as e:
        print("⚠️ 打开 Allure 报告失败：", e)

def main():
    proc = start_mock_server()
    try:
        if not wait_for_health():
            print("Mock server did not become healthy in time. See server logs.")
            try:
                out = proc.stdout.read()
                print("Server stdout:\n", out)
            except Exception:
                pass
            proc.terminate()
            proc.wait()
            sys.exit(2)

        rc = run_pytest()
        if rc != 0:
            print("pytest returned non-zero exit code:", rc)

        gen_rc = generate_allure_report()
        if gen_rc == 0:
            print("✅ Allure report generated at:", os.path.abspath(ALLURE_REPORT_DIR))
            print("正在打开 Allure 报告 ...")
            open_allure_report()
        else:
            print("❌ Allure 生成失败（检查 allure 是否安装并在 PATH 中）。")
            print("你可以手动运行： allure generate allure-results -o allure-report --clean")
    finally:
        print("Stopping mock server...")
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

if __name__ == "__main__":
    main()
