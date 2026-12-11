# run_all.py
import subprocess
import time
import requests
import os
import sys
import shutil
import signal


os.system('taskkill /F /IM python.exe /FI "WINDOWTITLE eq *mock_server*" >nul 2>nul')


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOCK_DIR = os.path.join(BASE_DIR, "mock_server")
MOCK_APP = os.path.join(MOCK_DIR, "app.py")

def find_allure():
    p = shutil.which("allure")
    if p:
        return p
    fallback = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"
    if os.path.exists(fallback):
        return fallback
    return None

def wait_health(url="http://127.0.0.1:5000/health", timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            time.sleep(0.5)
    return False

def run_all():
    print("Starting Mock Server ...")
    print("workdir:", BASE_DIR)
    print("mock_server_path:", MOCK_APP)

    if not os.path.exists(MOCK_APP):
        print("ERROR: mock_server app.py not found:", MOCK_APP)
        sys.exit(1)

    cmd = [sys.executable, "-u", MOCK_APP]
    print("cmd:", cmd)
    print("cwd:", MOCK_DIR)

    proc = subprocess.Popen(
        cmd,
        cwd=MOCK_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    # read stdout until server indicates it's running
    started = False
    start = time.time()
    while time.time() - start < 25:
        line = proc.stdout.readline()
        if line:
            print("[mock]", line.rstrip())
            if "starting on" in line.lower() or "running on" in line.lower() or "/health" in line:
                started = True
                break
        else:
            time.sleep(0.2)

    if not started:
        print("Mock server failed to start. Dumping logs:")
        try:
            print(proc.stdout.read())
        except Exception:
            pass
        proc.terminate()
        sys.exit(1)

    if not wait_health():
        print("Health check failed.")
        proc.terminate()
        sys.exit(1)

    print("Mock Server ready. Running pytest ...")
    pytest_cmd = [sys.executable, "-m", "pytest", "-s", "-q", "--alluredir=./reports/allure-results"]
    r = subprocess.run(pytest_cmd, cwd=BASE_DIR)
    print("pytest exit code:", r.returncode)

    # generate Allure report if available
    allure_cmd = find_allure()
    if allure_cmd:
        print("Generating Allure report using:", allure_cmd)
        try:
            subprocess.run([allure_cmd, "generate", "./reports/allure-results", "-o", "./reports/allure-report", "--clean"], cwd=BASE_DIR, check=True)
            print("Allure report generated at ./reports/allure-report/index.html")
        except Exception as e:
            print("Allure generation failed:", e)
    else:
        print("Allure CLI not found. Skipping report generation.")

    print("Stopping Mock Server ...")
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                # Windows fallback
                if os.name == "nt":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)])
                else:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                    except Exception:
                        proc.kill()
    except Exception as e:
        print("Failed to stop mock server:", e)

    print("Done.")

if __name__ == "__main__":
    run_all()
