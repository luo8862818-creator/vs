#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键运行脚本：启动 Mock Server -> 运行 pytest -> 生成 Allure 报告
修正点：
 - 使用 subprocess.run 列表参数，避免 shell 对包含空格路径拆分
 - 指定 cwd 为项目根目录
 - 更稳健地检查 Allure 是否存在
"""

import subprocess
import time
import os
import signal
import sys
import shutil

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MOCK_SERVER = os.path.join(PROJECT_ROOT, "mock_server.py")
ALLURE_RESULTS = os.path.join(PROJECT_ROOT, "allure-results")
ALLURE_REPORT = os.path.join(PROJECT_ROOT, "allure-report")
PYTEST_CMD = [sys.executable, "-m", "pytest", "-s", "-q", "tests", f"--alluredir={ALLURE_RESULTS}"]


def run_mock_server():
    print("🚀 启动 Mock Server ...")
    # 使用 Popen 启动 mock_server.py（不使用 shell）
    proc = subprocess.Popen([sys.executable, MOCK_SERVER], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=PROJECT_ROOT)
    # 给服务器一些启动时间并检查端口（简易等待）
    time.sleep(1.5)
    # 简单检查进程是否还活着
    if proc.poll() is not None:
        # 进程已退出，显示 stderr
        stderr = proc.stderr.read().decode(errors="ignore") if proc.stderr is not None else ""
        stdout = proc.stdout.read().decode(errors="ignore") if proc.stdout is not None else ""
        print("Mock Server 未能启动，输出如下：")
        print(stdout)
        print(stderr)
        raise RuntimeError("Mock server failed to start")
    print("✅ Mock Server 已就绪。 (PID=%s)" % proc.pid)
    return proc


def run_pytest():
    print("▶ 开始执行 pytest 测试 ...")
    # 确保上一次的结果目录清空
    if os.path.exists(ALLURE_RESULTS):
        try:
            shutil.rmtree(ALLURE_RESULTS)
        except Exception:
            pass
    os.makedirs(ALLURE_RESULTS, exist_ok=True)

    # 以参数列表形式运行 pytest（避免路径空格问题），并把 cwd 设置为项目根
    result = subprocess.run(PYTEST_CMD, cwd=PROJECT_ROOT)
    print("pytest 返回码:", result.returncode)
    return result.returncode == 0


def generate_allure_report():
    print("▶ 生成 Allure 报告 ...")
    allure_bin = shutil.which("allure")
    if allure_bin is None:
        print("❗ 未检测到 allure 命令。请先安装 Allure（并确保 allure 在 PATH 中）。")
        print("   下载地址: https://github.com/allure-framework/allure2/releases")
        return False

    # 生成报告（使用参数列表避免 shell 问题）
    gen_cmd = [allure_bin, "generate", ALLURE_RESULTS, "-o", ALLURE_REPORT, "--clean"]
    p = subprocess.run(gen_cmd, cwd=PROJECT_ROOT)
    if p.returncode != 0:
        print("❌ Allure generate 失败，返回码：", p.returncode)
        return False
    print(f"✅ 报告已生成: {ALLURE_REPORT}")

    # 打开报告（非阻塞）
    open_cmd = [allure_bin, "open", ALLURE_REPORT]
    try:
        subprocess.Popen(open_cmd, cwd=PROJECT_ROOT)
    except Exception:
        print("⚠️ 无法自动打开报告（可能在无 GUI 环境）。你可以手动运行: allure open", ALLURE_REPORT)
    return True


def main():
    print("=" * 60)
    print("🏥 医疗接口自动化测试 - 一键执行脚本")
    print("=" * 60)

    mock_proc = None
    try:
        mock_proc = run_mock_server()
    except Exception as e:
        print("❌ 启动 Mock Server 失败:", e)
        return

    try:
        success = run_pytest()
        if success:
            generate_allure_report()
        else:
            print("❌ 测试失败，未生成报告。")
    finally:
        print("🛑 关闭 Mock Server ...")
        if mock_proc:
            try:
                mock_proc.terminate()
                # 等待短暂时间确保退出
                try:
                    mock_proc.wait(timeout=3)
                except Exception:
                    mock_proc.kill()
            except Exception:
                pass
        print("✅ 测试流程已结束。")


if __name__ == "__main__":
    main()
