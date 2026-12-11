import time, requests, subprocess
from mock_server import app as mock_app_module
import os

if __name__ == "__main__":
    print("🏥 自动化测试启动")

    # 启动 Mock Server
    server = mock_app_module.run_app()
    BASE = f"http://127.0.0.1:{server.port}"
    print(f"Mock Server 端口: {server.port}")

    # 等待 /health 就绪
    for i in range(30):
        try:
            r = requests.get(f"{BASE}/health", timeout=1)
            if r.status_code == 200:
                print(f"✅ Mock Server 已就绪: {BASE}")
                break
        except Exception as e:
            print(f"等待 Mock Server 就绪... ({i+1}s) 错误: {e}")
            time.sleep(1)
    else:
        print("❌ Mock Server 超时未就绪")
        server.shutdown()
        exit(1)

    # 设置环境变量，让 pytest 测试知道 BASE
    os.environ["MOCK_BASE_URL"] = BASE

    # 执行 pytest 测试
    print("▶ 开始执行 pytest 测试 ...")
    subprocess.run("pytest tests --alluredir=allure-results -s -v", shell=True)

    # 生成 Allure 报告
    try:
        subprocess.run("allure serve allure-results", shell=True)
    except:
        print("⚠️ 未检测到 Allure CLI，请先安装 allure 命令行工具。")

    # 关闭 Mock Server
    server.shutdown()
    print("✅ 全流程完成。")
