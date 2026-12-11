import subprocess
import time
import os
import signal
import sys
import webbrowser

def run_all():
    # 启动 mock server
    server = subprocess.Popen([sys.executable, "mock_server.py"])
    print("🚀 Mock server 启动中...")
    time.sleep(2)  # 等待服务启动

    try:
        # 运行 pytest 并生成 allure 报告原始结果
        print("🧪 开始运行测试...")
        subprocess.run(
            [sys.executable, "-m", "pytest", "test_alarm_api.py", "--alluredir=./allure-results"],
            check=True
        )

        # 生成 allure 报告
        print("📊 生成 Allure 报告...")
        gen_cmd = 'allure generate "./allure-results" -o "./allure-report" --clean'
        subprocess.run(gen_cmd, shell=True, check=True)

        report_path = os.path.abspath("./allure-report/index.html")
        print("✅ 流程完成！报告路径:", report_path)

        # 自动打开报告
        try:
            open_cmd = 'allure open "./allure-report"'
            subprocess.Popen(open_cmd, shell=True)
            print("🌐 已尝试用 `allure open` 打开报告")
        except Exception:
            webbrowser.open(f"file:///{report_path}")
            print("🌐 已尝试用默认浏览器打开报告")

    finally:
        # 关闭 mock server
        try:
            if sys.platform.startswith("win"):
                server.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                os.kill(server.pid, signal.SIGTERM)
        except Exception:
            server.kill()
        print("🛑 Mock server 已关闭")

if __name__ == "__main__":
    run_all()
