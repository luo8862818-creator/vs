#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键执行脚本：
1️⃣ 启动 Mock Server
2️⃣ 执行 pytest 测试
3️⃣ 生成 Allure 报告
"""

import subprocess
import time
import os
import signal
import sys

# Allure 绝对路径（根据你的 where allure 输出设置）
ALLURE_PATH = r"D:\app\allure-2.35.1\allure-2.35.1\bin\allure.bat"

# 启动 Mock Server
mock_server_cmd = ["python", "mock_server/mock_server.py"]
mock_process = subprocess.Popen(mock_server_cmd)
print("🚀 启动 Mock Server ...")
time.sleep(2)

try:
    print("▶ 开始执行 pytest 测试 ...")
    subprocess.run(["pytest", "tests", "--alluredir=reports/allure-results", "-s", "-v"], check=True)

    print("📊 生成 Allure 报告 ...")
    subprocess.run([ALLURE_PATH, "generate", "reports/allure-results", "-o", "reports/allure-report", "--clean"], check=True)

    print("🌐 打开 Allure 报告 ...")
    subprocess.run([ALLURE_PATH, "open", "reports/allure-report"])

except subprocess.CalledProcessError as e:
    print(f"❌ 执行出错: {e}")
    sys.exit(1)

finally:
    print("🧹 关闭 Mock Server ...")
    os.kill(mock_process.pid, signal.SIGTERM)
