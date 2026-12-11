import subprocess
import time
import os
import signal
import sys
import webbrowser


def run_all():
    # 1. 启动 mock_server
    server = subprocess.Popen([sys.executable, "mock_server.py"])
    print("✅ mock_server 已启动...")
    time.sleep(2)  # 等待服务启动

    try:
        # 2. 执行 pytest 并生成 allure 原始结果
        print("✅ 开始执行 pytest 测试...")
        subprocess.run(
            [sys.executable, "-m", "pytest", "test_get_alarms_percent.py", "--alluredir=./report"],
            check=True
        )

        # 3. 生成 allure 报告（需要本地安装 allure CLI）
        print("✅ 生成 allure 报告...")
        gen_cmd = 'allure generate "./report" -o "./report_html" --clean'
        subprocess.run(gen_cmd, shell=True, check=True)

        report_path = os.path.abspath("./report_html/index.html")
        print(f"🎉 测试流程完成！报告目录: {report_path}")

        # 4. 自动打开报告
        try:
            # 优先用 allure open
            open_cmd = 'allure open "./report_html"'
            subprocess.Popen(open_cmd, shell=True)
            print("🌐 已尝试用 `allure open` 打开报告")
        except Exception:
            # 如果 allure open 不行，就直接用浏览器打开 index.html
            webbrowser.open(f"file:///{report_path}")
            print("🌐 已尝试用浏览器直接打开报告")

    finally:
        # 5. 停止 mock_server
        try:
            if sys.platform.startswith("win"):
                server.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                os.kill(server.pid, signal.SIGTERM)
        except Exception:
            server.kill()
        print("🛑 mock_server 已关闭")


if __name__ == "__main__":
    run_all()
