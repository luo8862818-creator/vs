from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent


def main() -> int:
    env = os.environ.copy()
    prepare_runtime_env(env)

    allure = find_allure_command()
    if not allure:
        print("未检测到 allure 命令，无法打开报告。")
        print("请确认 tools/allure 已随包提供，或本机已安装 Allure。")
        return 1

    report_dir = ROOT_DIR / "reports" / "allure-report"
    index_file = report_dir / "index.html"
    if not index_file.exists():
        print(f"未找到已生成的 Allure 报告：{index_file}")
        print("请先运行 run_tests.bat 生成报告。")
        return 1

    cmd = [str(allure), "open", str(report_dir)]
    print("打开 Allure 报告：", " ".join(cmd))
    return run_command(cmd, env)


def prepare_runtime_env(env: dict[str, str]) -> None:
    java_home = ROOT_DIR / "tools" / "java"
    java_bin = java_home / "bin"
    java_exe = java_bin / ("java.exe" if os.name == "nt" else "java")
    if java_exe.exists():
        env["JAVA_HOME"] = str(java_home)
        env["PATH"] = str(java_bin) + os.pathsep + env.get("PATH", "")


def find_allure_command() -> Path | str | None:
    candidates = [
        ROOT_DIR / "tools" / "allure" / "bin" / ("allure.bat" if os.name == "nt" else "allure"),
        ROOT_DIR / "tools" / "allure-commandline" / "bin" / ("allure.bat" if os.name == "nt" else "allure"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return shutil.which("allure")


def run_command(command: list[str], env: dict[str, str]) -> int:
    if os.name == "nt" and command[0].lower().endswith((".bat", ".cmd")):
        return subprocess.call(subprocess.list2cmdline(command), cwd=ROOT_DIR, env=env, shell=True)
    return subprocess.call(command, cwd=ROOT_DIR, env=env)


if __name__ == "__main__":
    sys.exit(main())
