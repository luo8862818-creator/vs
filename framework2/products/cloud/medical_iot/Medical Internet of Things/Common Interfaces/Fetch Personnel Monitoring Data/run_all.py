import subprocess
import time
import os
import signal
import requests
import shutil
import sys

def wait_for_mock_server(url="http://127.0.0.1:5000/health", timeout=10):
    """等待 Mock Server 启动"""
    for i in range(timeout):
        try:
            r = requests.get(url)
            if r.status_code == 200:
                print("✅ Mock Server 就绪")
                return True
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(1)
    print("❌ Mock Server 启动失败")
    return False


def find_allure_command():
    """
    查找 allure 命令路径（兼容 Windows）
    - 优先使用系统 PATH 中的 allure
    - 若未找到，则尝试使用本地 allure.bat 或 allure 命令路径
    """
    allure_path = shutil.which("allure")
    if allure_path:
        return allure_path

    # 尝试 Windows 下默认安装位置
    possible_paths = [
        r"C:\Program Files\Allure\bin\allure.bat",
        r"C:\allure\bin\allure.bat"
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path

    return None


def run_all():
    print("🚀 启动 Mock Server ...")
    mock_process = subprocess.Popen(
        [sys.executable, "mock_server/app.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    if not wait_for_mock_server():
        mock_process.terminate()
        return

    print("▶ 开始执行 pytest 测试 ...")
    subprocess.run(["pytest", "-s", "-q", "--alluredir=allure-results"], check=False)

    print("▶ 生成 Allure 报告 ...")
    allure_cmd = find_allure_command()
    if not allure_cmd:
        print("⚠️ 未检测到 Allure 命令行工具，请手动安装：")
        print("   1. 访问 https://allurereport.org/docs/ 或执行：scoop install allure")
        print("   2. 或使用 pip 安装 allure-pytest（仅生成结果，不带UI）")
        print("   3. 也可以直接查看 allure-results 文件夹内容")
    else:
        subprocess.run([allure_cmd, "generate", "allure-results", "-o", "allure-report", "--clean"], check=False)
        print("📊 报告已生成，可运行以下命令查看:")
        print(f"    \"{allure_cmd}\" open allure-report")

    # 结束 mock server
    mock_process.send_signal(signal.SIGTERM)
    print("🧹 已关闭 Mock Server")


if __name__ == "__main__":
    run_all()
