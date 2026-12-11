import os
import subprocess
import time
import requests
import logging
import signal

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

MOCK_SERVER_PORT = 8899
MOCK_SERVER_URL = f"http://127.0.0.1:{MOCK_SERVER_PORT}/health"
REPORT_DIR = "allure-report"
RESULT_DIR = "allure-results"

# 你的 allure.bat 绝对路径
ALLURE_PATH = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"


def wait_for_mock_server(url, timeout=30):
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            if requests.get(url, timeout=2).status_code == 200:
                logging.info("✅ Mock Server 已就绪！")
                return True
        except requests.exceptions.RequestException:
            time.sleep(1)
    logging.error("❌ Mock Server 未在预期时间内响应。")
    return False


def main():
    logging.info("=== run_all.py 启动 ===")

    # 启动 Mock Server
    logging.info("🚀 启动 Mock Server ...")
    mock_proc = subprocess.Popen(["python", "mock_server/mock_server.py"])
    logging.info(f"✅ Mock Server 进程启动 (PID={mock_proc.pid})")

    logging.info("⏳ 等待 Mock Server 可用 ...")
    if not wait_for_mock_server(MOCK_SERVER_URL):
        mock_proc.terminate()
        return

    # 运行 pytest 测试
    logging.info("▶ 开始执行 pytest 测试 ...")
    result = subprocess.run(["pytest", "-s", "-q", "tests", f"--alluredir={RESULT_DIR}"])
    if result.returncode != 0:
        logging.error("❌ 测试失败。停止流程。")
        mock_proc.terminate()
        return
    logging.info("✅ 所有测试执行成功！")

    # 生成 Allure 报告（使用绝对路径）
    logging.info("🧩 生成 Allure 报告 ...")
    subprocess.run([ALLURE_PATH, "generate", RESULT_DIR, "-o", REPORT_DIR, "--clean"], shell=True)
    logging.info("✅ Allure 报告生成完成！")

    # 等待确保报告完全写入
    logging.info("🕒 检查 Allure 报告文件是否完全生成...")
    index_path = os.path.join(REPORT_DIR, "index.html")
    for _ in range(15):  # 最长等 15 秒
        if os.path.exists(index_path) and os.path.getsize(index_path) > 1000:
            logging.info("✅ 报告文件已生成完毕。")
            break
        time.sleep(1)
    else:
        logging.warning("⚠️ 等待超时，仍将尝试打开报告。")

    # 延迟 10 秒再打开报告，防止 Loading
    logging.info("🕒 延迟 10 秒后自动打开报告 ...")
    time.sleep(10)

    report_path = os.path.abspath(index_path)
    logging.info(f"📂 打开报告路径: file:///{report_path}")
    os.startfile(report_path)

    # 关闭 Mock Server
    logging.info("🧹 停止 Mock Server ...")
    mock_proc.send_signal(signal.SIGTERM)
    mock_proc.wait()
    logging.info("✅ 已结束 Mock Server 进程。")
    logging.info("=== 全部流程完成 ===")


if __name__ == "__main__":
    main()
