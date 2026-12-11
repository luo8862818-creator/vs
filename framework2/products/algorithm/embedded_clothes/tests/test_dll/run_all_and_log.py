# -*- coding: utf-8 -*-
"""
批量运行 tests/test_dll/ 下的全部用例, 将输出保存为带时间戳的日志文件, 便于跨运行结果对比.

覆盖范围:
  - 普通脚本: test_dll.py, audit_dll_vs_doc.py (独立 python 进程, 输出落日志)
  - pytest 用例: test_interface_boundary.py 及 test_dll_script_wrapper.py (pytest 收集,
    结果写入 report/allure-results, 与 test_business 业务用例合并到同一份 Allure 报告)

日志位置: logs/test_dll/<时间戳>/
  - <脚本名>.log   每个脚本的完整 stdout+stderr
  - test_dll_pytest.log  pytest 用例的完整 stdout+stderr
  - summary.txt    本次运行汇总(时间/退出码/状态)
  - latest/        最近一次运行的拷贝(便于直接查看最新结果, 免去找时间戳目录)

对比用法:
  diff logs/test_dll/<旧时间戳>/test_dll.log logs/test_dll/<新时间戳>/test_dll.log

注意:
  - test_dll.py 内部用相对路径 ./libs/..., 故以 cwd=项目根目录 运行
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
# pytest 用例(边界/契约 + 普通脚本的 Allure 包装)结果追加到与业务用例同一份 Allure 数据目录
ALLURE_RESULTS = os.path.join(PROJECT_ROOT, "report", "allure-results")

# 需要运行的普通脚本(按顺序, 独立 python 进程, 输出落日志)
SCRIPTS = [
    "test_dll.py",
    "audit_dll_vs_doc.py",
]

# 由 pytest 收集运行的用例目录(边界契约用例 + test_dll_script_wrapper 包装用例)
PYTEST_DIR = os.path.join(PROJECT_ROOT, "tests", "test_dll")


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

    # pytest 边界/契约用例 + 普通脚本的 Allure 包装用例
    # -o addopts= 覆盖 pytest.ini 里的 --clean-alluredir, 避免清掉业务用例已生成的结果, 追加到同一 allure-results
    print("\n>>> 运行 pytest 用例 (tests/test_dll) ...")
    pytest_log = os.path.join(run_dir, "test_dll_pytest.log")
    pytest_cmd = [
        sys.executable, "-m", "pytest", PYTEST_DIR,
        "-o", "addopts=",
        f"--alluredir={ALLURE_RESULTS}",
        "-v", "--tb=short",
    ]
    with open(pytest_log, "w", encoding="utf-8") as f:
        f.write(f"===== pytest tests/test_dll  @  {ts} =====\n")
        f.write(f"cmd: {' '.join(pytest_cmd)}\n")
        f.write(f"cwd: {PROJECT_ROOT}\n")
        f.write("=" * 80 + "\n")
        proc = subprocess.run(
            pytest_cmd,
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

    pytest_rc = proc.returncode
    pytest_status = "PASS" if pytest_rc == 0 else f"EXIT={pytest_rc}"
    results.append(("test_dll_pytest", pytest_rc, pytest_status, pytest_log))
    print(f"    -> {pytest_status}  日志: {pytest_log}")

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
        f.write("注: test_dll_pytest 退出码即 pytest 退出码, 0=全部通过(含 xfail), 非0=存在失败用例\n")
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

    # 退出码以 pytest 用例结果为准; audit 退出码 1 属预期差异, 不抬高退出码
    return pytest_rc


if __name__ == "__main__":
    sys.exit(main())
