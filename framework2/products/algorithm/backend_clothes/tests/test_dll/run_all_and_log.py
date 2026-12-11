# -*- coding: utf-8 -*-
"""
批量运行 tests/test_dll/ 下的全部测试脚本, 将每个脚本的输出保存为带时间戳的日志文件, 便于跨运行结果对比.

日志位置: logs/test_dll/<时间戳>/
  - <脚本名>.log   每个脚本的完整 stdout+stderr
  - summary.txt    本次运行汇总(时间/退出码/状态)
  - latest/        最近一次运行的拷贝(便于直接查看最新结果, 免去找时间戳目录)

对比用法:
  diff logs/test_dll/<旧时间戳>/test_dll.log logs/test_dll/<新时间戳>/test_dll.log

注意:
  - 各测试脚本统一从 core/api/dll_config.py 读取绝对 DLL 路径, cwd 不影响加载
  - audit_dll_vs_doc.py 退出码 1 = 检测到 DLL 与文档差异(属预期), 0 = 一致
  - logs/ 已在 .gitignore 中, 不会被提交

用法:
  python tests/test_dll/run_all_and_log.py
"""
import os
import sys
import shutil
import subprocess
import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
TEST_DIR = os.path.join(PROJECT_ROOT, "tests", "test_dll")
LOG_ROOT = os.path.join(PROJECT_ROOT, "logs", "test_dll")

# 需要运行的脚本(按顺序: 冒烟 -> 健壮性 -> 新接口语义回环 -> 导出一致性)
SCRIPTS = [
    "test_dll.py",
    "test_sleep_info_control_chars.py",
    "test_mattress_hrv_stage.py",
    "audit_dll_vs_doc.py",
]


def main():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(LOG_ROOT, ts)
    os.makedirs(run_dir, exist_ok=True)

    # 强制子进程 UTF-8 输出, 避免中文在捕获时乱码
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    results = []
    print("=" * 80)
    print(f"批量运行 test_dll 脚本, 日志目录: {run_dir}")
    print(f"cwd: {PROJECT_ROOT}")
    print("=" * 80)

    for script in SCRIPTS:
        script_path = os.path.join(TEST_DIR, script)
        log_path = os.path.join(run_dir, script.replace(".py", ".log"))
        if not os.path.exists(script_path):
            print(f"\n>>> 跳过(不存在): {script}")
            results.append((script, -1, "MISSING", log_path))
            continue

        print(f"\n>>> 运行 {script} ...")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"===== {script}  @  {ts} =====\n")
            f.write(f"cmd: {sys.executable} {script_path}\n")
            f.write(f"cwd: {PROJECT_ROOT}\n")
            f.write("=" * 80 + "\n")
            proc = subprocess.run(
                [sys.executable, script_path],
                cwd=PROJECT_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            out = proc.stdout.decode("utf-8", errors="replace")
            f.write(out)
            if not out.endswith("\n"):
                f.write("\n")
            f.write("=" * 80 + "\n")
            f.write(f"退出码: {proc.returncode}\n")

        status = "PASS" if proc.returncode == 0 else f"EXIT={proc.returncode}"
        results.append((script, proc.returncode, status, log_path))
        print(f"    -> {status}  日志: {log_path}")

    # 汇总文件
    summary_path = os.path.join(run_dir, "summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("test_dll 批量运行汇总\n")
        f.write(f"时间: {ts}\n")
        f.write(f"日志目录: {run_dir}\n")
        f.write(f"cwd: {PROJECT_ROOT}\n")
        f.write("=" * 80 + "\n")
        for script, rc, status, log in results:
            f.write(f"{script:38} {status:14} -> {log}\n")
        f.write("=" * 80 + "\n")
        f.write("注: audit_dll_vs_doc.py 退出码 1=检测到DLL与文档差异(属预期), 0=一致\n")
        f.write("对比两次结果: diff logs/test_dll/<旧时间戳>/<脚本>.log logs/test_dll/<新时间戳>/<脚本>.log\n")

    # latest 拷贝(便于直接查看最新结果)
    latest_dir = os.path.join(LOG_ROOT, "latest")
    if os.path.exists(latest_dir):
        shutil.rmtree(latest_dir)
    shutil.copytree(run_dir, latest_dir)

    print("\n" + "=" * 80)
    print("运行完成")
    print(f"本次日志目录: {run_dir}")
    print(f"最新结果拷贝: {latest_dir}")
    print(f"汇总文件:     {summary_path}")
    print("=" * 80)
    print("各脚本状态:")
    for script, rc, status, _ in results:
        print(f"  {script:38} {status}")


if __name__ == "__main__":
    main()
