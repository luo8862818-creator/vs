from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_root() -> Path:
    """Editable root directory.

    Development: project directory.
    PyInstaller exe: directory containing the exe.
    """
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def bundle_root() -> Path:
    """Read-only bundled resource directory."""
    return Path(getattr(sys, "_MEIPASS", app_root())).resolve()


ROOT_DIR = app_root()
BUNDLE_DIR = bundle_root()

DEFAULT_TEST_SEQUENCE = [
    "data/cases/login/test_login.yaml",
    "tests/test_mqtt_latest_cloth_data.py",
    "data/cases/save_user_info/test_save_user_info.yaml",
    "data/cases/get_user_info/test_get_user_info.yaml",
    "data/cases/personal_center_flow/test_save_then_get_user_info.yaml",
    "data/cases/active_dress/test_active_dress.yaml",
    "data/cases/bind_dress/test_bind_dress.yaml",
    "data/cases/unbind_dress/test_unbind_dress.yaml",
    "data/cases/dress/test_dress.yaml",
    "data/cases/device_flow/test_bind_then_query_dress.yaml",
    "data/cases/device_flow/test_unbind_then_query_dress.yaml",
    "data/cases/family_list_wx/test_family_list_wx.yaml",
    "data/cases/family_user_qrcode/test_family_user_qrcode.yaml",
    "data/cases/family_user_info/test_family_user_info.yaml",
    "data/cases/family_unfollow/test_family_unfollow.yaml",
    "data/cases/family_follow/test_family_follow.yaml",
    "data/cases/family_invite_pending/test_family_invite_pending.yaml",
    "data/cases/family_invite_confirm/test_family_invite_confirm.yaml",
    "data/cases/family_update_nickname_remark/test_family_update_nickname_remark.yaml",
    "data/cases/family_flow/test_qrcode_invite_reject.yaml",
    "data/cases/family_flow/test_target_invite_accept.yaml",
    "data/cases/family_flow/test_update_nickname_then_list.yaml",
    "data/cases/music_get_list/test_music_get_list.yaml",
    "data/cases/music_add_loved/test_music_add_loved.yaml",
    "data/cases/music_cancel_loved/test_music_cancel_loved.yaml",
    "data/cases/music_flow/test_add_loved_then_query.yaml",
    "data/cases/music_flow/test_cancel_loved_then_query.yaml",
    "data/cases/customer_send_suggestion/test_customer_send_suggestion.yaml",
    "data/cases/setting_update_sensitivity/test_setting_update_sensitivity.yaml",
    "data/cases/setting_get_sensitivity/test_setting_get_sensitivity.yaml",
    "data/cases/setting_flow/test_sensitivity_update_then_get.yaml",
    "data/cases/module_sleep_info/test_module_sleep_info.yaml",
    "data/cases/module_list/test_module_list.yaml",
    "data/cases/history_flow/test_parse_history_then_query.yaml",
    "data/cases/latest_cloth_data_with_bcg/test_latest_cloth_data_with_bcg.yaml",
    "data/cases/history_temp_sweat_chart_dress/test_history_temp_sweat_chart_dress.yaml",
    "data/cases/history_exercise_amount/test_history_exercise_amount.yaml",
    "data/cases/history_alarm_overview_dress/test_history_alarm_overview_dress.yaml",
    "data/cases/history_stress_tired_chart_dress/test_history_stress_tired_chart_dress.yaml",
    "data/cases/history_hr_resp/test_history_hr_resp.yaml",
    "data/cases/sleep_history/test_sleep_history.yaml",
    "data/cases/sleep_history_by_duration/test_sleep_history_by_duration.yaml",
    "data/cases/ai_sleep_report_v2/test_ai_sleep_report_v2.yaml",
    "data/cases/latest_history_time/test_latest_history_time.yaml",
    "data/cases/parse_history_data/test_parse_history_data.yaml",
    "data/cases/parse_bcg_history_data/test_parse_bcg_history_data.yaml",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="一键运行接口自动化测试并生成 Allure 报告")
    parser.add_argument("--offline", action="store_true", help="只运行不依赖网络的离线校验")
    parser.add_argument("--skip-packet-build", action="store_true", help="跳过历史构造数据自动生成和同步")
    args, passthrough_args = parser.parse_known_args()
    args.pytest_args = passthrough_args

    os.environ["API_PROJECT_ROOT"] = str(ROOT_DIR)
    clean_runtime_dirs()

    pytest_args = _build_pytest_args(args)
    env = os.environ.copy()
    env["ALLURE_NO_ANALYTICS"] = "1"
    env["API_PROJECT_ROOT"] = str(ROOT_DIR)
    prepare_runtime_env(env)

    print("项目目录：", ROOT_DIR)
    if not args.offline and not args.skip_packet_build:
        if not prepare_history_packet_data():
            return 1
    elif args.skip_packet_build:
        print("已跳过历史构造数据自动生成和同步。")
    print("开始执行 pytest：", " ".join(pytest_args))
    pytest_result = run_pytest(pytest_args, env)

    generate_allure_report(env)
    print("输出数据目录：", ROOT_DIR / "outputs")
    print("失败分析文件：", ROOT_DIR / "reports" / "failed_cases_analysis.yaml")
    return pytest_result


def prepare_history_packet_data() -> bool:
    try:
        from src.utils.history_packet_sync import sync_history_packet_data

        print("开始生成并同步历史构造数据...")
        summary = sync_history_packet_data()
    except Exception as exc:
        print(f"历史构造数据生成或同步失败：{exc}")
        return False

    if summary.get("skipped"):
        print("历史构造数据自动生成已在 data/config.yaml 中关闭。")
        return True

    print(
        "历史构造数据同步完成："
        f" date={summary.get('generated_date')}, "
        f"records={summary.get('record_count')}, "
        f"packets={summary.get('packet_count')}, "
        f"total={summary.get('total')}"
    )
    print("同步摘要：", ROOT_DIR / "reports" / "history_packet_sync_summary.yaml")
    return True


def _build_pytest_args(args: argparse.Namespace) -> list[str]:
    if args.offline:
        selected = ["tests/test_protocol_parser.py"]
    elif args.pytest_args:
        selected = args.pytest_args
    else:
        selected = DEFAULT_TEST_SEQUENCE
    pytest_args = [
        "--rootdir",
        str(ROOT_DIR),
    ]
    config_file = ROOT_DIR / "pytest.ini"
    if config_file.exists():
        pytest_args.extend(["-c", str(config_file)])
    pytest_args.extend(_resolve_pytest_arg(arg) for arg in selected)
    return pytest_args


def _resolve_pytest_arg(arg: str) -> str:
    if arg.startswith("-"):
        return arg

    normalized = arg.replace("\\", "/")
    if is_frozen() and normalized.startswith("tests/"):
        return str(BUNDLE_DIR / normalized)
    return str(ROOT_DIR / normalized)


def run_pytest(pytest_args: list[str], env: dict[str, str]) -> int:
    if is_frozen():
        import pytest
        import conftest

        old_cwd = Path.cwd()
        os.chdir(ROOT_DIR)
        try:
            return int(pytest.main(pytest_args, plugins=[conftest]))
        finally:
            os.chdir(old_cwd)

    pytest_cmd = [sys.executable, "-m", "pytest", *pytest_args]
    result = subprocess.run(pytest_cmd, cwd=ROOT_DIR, check=False, env=env)
    return int(result.returncode)


def generate_allure_report(env: dict[str, str]) -> None:
    allure = find_allure_command()
    if not allure:
        print("未检测到 allure 命令，已保留 reports/allure-results。")
        print("提示：可将 Allure 解压到 tools/allure，或在本机安装 Allure 后重新运行。")
        return

    report_dir = ROOT_DIR / "reports" / "allure-report"
    result_dir = ROOT_DIR / "reports" / "allure-results"
    allure_cmd = build_allure_command(["generate", str(result_dir), "-o", str(report_dir), "--clean"])
    print("开始生成 Allure 报告：", " ".join(allure_cmd))
    result = _run_external_command(allure_cmd, env)
    print(f"Allure 报告目录：{report_dir}")
    if result.returncode == 0:
        open_cmd = build_allure_command(["open", str(report_dir)])
        print("自动打开 Allure 报告：", " ".join(open_cmd))
        _open_external_command(open_cmd, env)
    else:
        print(f"Allure 报告生成失败，返回码：{result.returncode}")


def prepare_runtime_env(env: dict[str, str]) -> None:
    """Prepare Java for Allure without forcing a fragile copied JDK first."""
    java_home = find_system_java_home() or bundled_java_home()
    java_bin = java_home / "bin"
    java_exe = java_bin / ("java.exe" if os.name == "nt" else "java")
    if java_exe.exists():
        env["JAVA_HOME"] = str(java_home)
        env["PATH"] = str(java_bin) + os.pathsep + env.get("PATH", "")


def find_allure_command() -> Path | str | None:
    """Prefer the project-bundled Allure, then fall back to system PATH."""
    candidates = [
        ROOT_DIR / "tools" / "allure" / "bin" / ("allure.bat" if os.name == "nt" else "allure"),
        ROOT_DIR / "tools" / "allure-commandline" / "bin" / ("allure.bat" if os.name == "nt" else "allure"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return shutil.which("allure")


def build_allure_command(args: list[str]) -> list[str]:
    """Build an Allure command.

    In packaged releases the project path may contain Chinese characters.
    Calling tools/allure/bin/allure.bat through cmd can mangle those paths, so
    prefer invoking the bundled Java command directly.
    """
    allure_lib = ROOT_DIR / "tools" / "allure" / "lib"
    allure_config = allure_lib / "config"
    if allure_lib.exists():
        for java_home in (find_system_java_home(), bundled_java_home()):
            java_exe = java_home / "bin" / ("java.exe" if os.name == "nt" else "java")
            if java_exe.exists():
                classpath = f"{allure_lib / '*'}{os.pathsep}{allure_config}"
                return [str(java_exe), "-classpath", classpath, "io.qameta.allure.CommandLine", *args]

    allure = find_allure_command()
    if not allure:
        raise FileNotFoundError("未检测到 allure 命令")
    return [str(allure), *args]


def find_system_java_home() -> Path | None:
    candidates: list[Path] = []
    java_home_env = os.environ.get("JAVA_HOME")
    if java_home_env:
        candidates.append(Path(java_home_env))

    candidates.extend(
        [
            Path(r"D:\app\JAVA\jdk"),
            Path(r"C:\Program Files\Java\latest"),
        ]
    )

    java_cmd = shutil.which("java")
    if java_cmd:
        candidates.append(Path(java_cmd).resolve().parent.parent)

    bundled = ROOT_DIR / "tools" / "java"
    for candidate in candidates:
        if not candidate:
            continue
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        if candidate == bundled.resolve() if bundled.exists() else False:
            continue
        java_exe = candidate / "bin" / ("java.exe" if os.name == "nt" else "java")
        if java_exe.exists() and (candidate / "lib").exists():
            return candidate
    return None


def bundled_java_home() -> Path:
    java_home = ROOT_DIR / "tools" / "java"
    if not java_home.exists() or _is_ascii_path(java_home):
        return java_home

    cache_root = Path(tempfile.gettempdir()) / "api_smartclothes_runtime"
    cached_java = cache_root / "java"
    source_marker = java_home / "release"
    target_marker = cached_java / "release"
    if _needs_java_cache_refresh(source_marker, target_marker):
        if cached_java.exists():
            shutil.rmtree(cached_java, onerror=_clear_readonly)
        cache_root.mkdir(parents=True, exist_ok=True)
        print("检测到内置 Java 位于中文路径，复制到临时英文路径：", cached_java)
        shutil.copytree(java_home, cached_java, ignore=shutil.ignore_patterns("src.zip", "demo", "sample", "man"))
    return cached_java


def _is_ascii_path(path: Path) -> bool:
    try:
        str(path).encode("ascii")
    except UnicodeEncodeError:
        return False
    return True


def _needs_java_cache_refresh(source_marker: Path, target_marker: Path) -> bool:
    if not target_marker.exists():
        return True
    if not source_marker.exists():
        return False
    return source_marker.stat().st_mtime_ns != target_marker.stat().st_mtime_ns


def _clear_readonly(func, path, exc_info) -> None:
    try:
        os.chmod(path, 0o777)
        func(path)
    except Exception:
        raise exc_info[1]


def _run_external_command(command: list[str], env: dict[str, str]) -> subprocess.CompletedProcess:
    log_path = ROOT_DIR / "reports" / "allure-command.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt" and command[0].lower().endswith((".bat", ".cmd")):
        with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
            result = subprocess.run(
                _quote_command(command),
                cwd=ROOT_DIR,
                check=False,
                env=env,
                shell=True,
                stdin=subprocess.DEVNULL,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
    else:
        with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
            result = subprocess.run(
                command,
                cwd=ROOT_DIR,
                check=False,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
    output = log_path.read_text(encoding="utf-8", errors="replace").strip()
    if output:
        print(output)
    return result


def _open_external_command(command: list[str], env: dict[str, str]) -> None:
    if os.name == "nt" and command[0].lower().endswith((".bat", ".cmd")):
        subprocess.Popen(
            _quote_command(command),
            cwd=ROOT_DIR,
            env=env,
            shell=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        subprocess.Popen(
            command,
            cwd=ROOT_DIR,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def _quote_command(command: list[str]) -> str:
    return subprocess.list2cmdline(command)


def clean_runtime_dirs() -> None:
    for folder in (
        ROOT_DIR / "outputs",
        ROOT_DIR / "reports" / "allure-results",
        ROOT_DIR / "reports" / "allure-report",
    ):
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
