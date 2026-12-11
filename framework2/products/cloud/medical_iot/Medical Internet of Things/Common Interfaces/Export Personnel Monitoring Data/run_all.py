import subprocess
import time
import os
import shutil
import psutil  # pip install psutil

print("=" * 60)
print("🏥 医疗接口自动化测试 - 一键执行脚本")
print("=" * 60)

# Allure 的绝对路径（你电脑上的路径）
ALLURE_PATH = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"

# 清理旧报告目录
for folder in ["./allure-results", "./allure-report"]:
    if os.path.exists(folder):
        print(f"🧹 清理旧目录: {folder}")
        shutil.rmtree(folder, ignore_errors=True)


def kill_process_by_name(name):
    """结束遗留的 mock_server 或 allure 进程"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline')
            if cmdline and any(name in str(part) for part in cmdline):
                print(f"🛑 结束旧进程: {name} (PID={proc.info['pid']})")
                proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue


# 结束遗留进程
kill_process_by_name("mock_server.py")
kill_process_by_name("allure")

# 启动 Mock Server
print("🚀 启动 Mock Server ...")
mock_server = subprocess.Popen(["python", "mock_server.py"])

# 等待 Mock Server 启动
print("⏳ 等待 Mock Server 就绪 ...")
time.sleep(2)

try:
    # 执行 pytest 并生成 allure 原始数据
    print("▶ 开始执行 pytest 测试 ...")
    subprocess.run(["pytest", "test_export_data.py", "--alluredir=./allure-results", "-s"], check=True)

    # 生成并打开 allure 报告
    print("📊 生成 Allure 报告 ...")
    subprocess.run([ALLURE_PATH, "generate", "./allure-results", "-o", "./allure-report", "--clean"], check=True)
    time.sleep(1)

    print("🌐 打开 Allure 报告网页 ...")
    subprocess.Popen([ALLURE_PATH, "open", "./allure-report"])

except subprocess.CalledProcessError as e:
    print(f"❌ 测试或报告生成失败: {e}")

finally:
    print("🛑 关闭 Mock Server ...")
    try:
        mock_server.terminate()
    except Exception:
        pass
