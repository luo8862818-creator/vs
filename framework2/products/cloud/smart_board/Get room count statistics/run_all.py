import subprocess
import time
import os
import signal
import sys


def run_all():
    # 判断操作系统
    is_windows = sys.platform.startswith("win")

    if is_windows:
        mock_server = subprocess.Popen(
            ["python", "mock_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        mock_server = subprocess.Popen(
            ["python3", "mock_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid
        )

    print("✅ Mock server 已启动 (端口 5000)...")
    time.sleep(2)  # 等待服务器启动

    try:
        # 执行 pytest + allure
        print("🚀 开始执行测试...")
        subprocess.run(
            ["pytest", "test_get_room_count.py", "--alluredir=./allure-results"],
            check=True
        )

        print("📊 生成 Allure 报告...")
        cmd = 'allure generate "./allure-results" -o "./allure-report" --clean'
        res = subprocess.run(cmd, shell=True)  # Windows 下必须用 shell=True

        if res.returncode == 0:
            print("✅ Allure 报告已生成: ./allure-report/index.html")
            print("🌐 你可以运行以下命令直接启动本地报告服务：")
            print("    allure open ./allure-report")
        else:
            print("❌ Allure 报告生成失败，请检查 allure 是否已正确安装并配置 PATH")

    finally:
        if is_windows:
            mock_server.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(os.getpgid(mock_server.pid), signal.SIGTERM)

        print("🛑 Mock server 已关闭")


if __name__ == "__main__":
    run_all()
