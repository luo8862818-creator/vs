from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
PACKAGE_NAME = "API_智能服装小程序_20260803"


def main() -> int:
    _ensure_pyinstaller()

    build_dir = ROOT_DIR / "build"
    dist_dir = ROOT_DIR / "dist"
    release_dir = dist_dir / PACKAGE_NAME
    release_zip = dist_dir / f"{PACKAGE_NAME}.zip"

    if release_dir.exists():
        _remove_tree(release_dir)
    if release_zip.exists():
        release_zip.unlink()

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--clean",
        "--noconfirm",
        "--onefile",
        "--console",
        "--name",
        PACKAGE_NAME,
        "--paths",
        str(ROOT_DIR),
        "--add-data",
        f"{ROOT_DIR / 'tests'}{os.pathsep}tests",
        "--hidden-import",
        "conftest",
        "--collect-submodules",
        "src",
        "--collect-submodules",
        "pytest_yaml_sanmu",
        "--collect-submodules",
        "pytest_yaml",
        "--collect-data",
        "pytest_yaml",
        "--collect-submodules",
        "jinja2",
        "--collect-submodules",
        "allure_pytest",
        "--copy-metadata",
        "pytest-yaml-sanmu",
        "--copy-metadata",
        "allure-pytest",
        "--copy-metadata",
        "pytest",
        str(ROOT_DIR / "run_tests.py"),
    ]

    print("开始 PyInstaller 打包：")
    print(" ".join(command))
    result = subprocess.run(command, cwd=ROOT_DIR, check=False)
    if result.returncode != 0:
        return result.returncode

    exe_path = dist_dir / f"{PACKAGE_NAME}.exe"
    if not exe_path.exists():
        raise FileNotFoundError(f"未找到生成的 exe：{exe_path}")

    release_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(exe_path, release_dir / exe_path.name)
    shutil.copytree(ROOT_DIR / "data", release_dir / "data")
    _copy_packet_builder_if_available(release_dir)
    _copy_allure_if_available(release_dir)
    _copy_java_if_available(release_dir)
    (release_dir / "reports").mkdir(parents=True, exist_ok=True)
    (release_dir / "outputs").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_DIR / "pytest.ini", release_dir / "pytest.ini")
    shutil.copy2(ROOT_DIR / "READ.md", release_dir / "READ.md")
    training_doc = ROOT_DIR / "自动化测试工具使用培训.md"
    if training_doc.exists():
        shutil.copy2(training_doc, release_dir / training_doc.name)
    package_training_doc = ROOT_DIR / "打包版使用培训.md"
    if package_training_doc.exists():
        shutil.copy2(package_training_doc, release_dir / package_training_doc.name)
    _write_run_bat(release_dir)

    _zip_directory(release_dir, release_zip)
    print("打包完成：", release_dir)
    print("压缩包：", release_zip)
    print("说明：data/ 是外置目录，使用者可以直接修改配置和用例。")
    return 0


def _ensure_pyinstaller() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError as exc:
        raise SystemExit(
            "未安装 PyInstaller，请先执行：\n"
            "pip install pyinstaller\n"
            "然后重新运行：python build_exe.py"
        ) from exc


def _write_run_bat(release_dir: Path) -> None:
    bat = release_dir / "run_tests.bat"
    bat.write_text(
        "@echo off\n"
        "setlocal\n"
        "cd /d \"%~dp0\"\n"
        "set \"APP_EXE=\"\n"
        "for %%F in (\"%~dp0*.exe\") do set \"APP_EXE=%%~fF\"\n"
        "if not defined APP_EXE (\n"
        "  echo No exe file found in %~dp0\n"
        "  exit /b 1\n"
        ")\n"
        "\"%APP_EXE%\" %*\n"
        "set \"EXIT_CODE=%ERRORLEVEL%\"\n"
        "echo.\n"
        "echo Finished. Exit code: %EXIT_CODE%\n"
        "pause\n"
        "exit /b %EXIT_CODE%\n",
        encoding="ascii",
    )


def _copy_allure_if_available(release_dir: Path) -> None:
    allure_cmd = shutil.which("allure")
    if not allure_cmd:
        print("未找到本机 allure 命令，发布包不会内置 Allure。")
        return

    allure_bin = Path(allure_cmd).resolve().parent
    allure_root = allure_bin.parent
    bundled_dir = release_dir / "tools" / "allure"
    print("拷贝内置 Allure：", allure_root)
    shutil.copytree(allure_root, bundled_dir)


def _copy_packet_builder_if_available(release_dir: Path) -> None:
    source = ROOT_DIR / "tools" / "packet_builder"
    if not source.exists():
        print("未找到历史数据构造器 tools/packet_builder，发布包不会内置该工具。")
        return

    target = release_dir / "tools" / "packet_builder"
    print("拷贝历史数据构造器：", source)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def _copy_java_if_available(release_dir: Path) -> None:
    java_home = _find_java_home()
    if not java_home:
        print("未找到可内置的 Java，发布包不会内置 Java。")
        return

    bundled_dir = release_dir / "tools" / "java"
    print("拷贝内置 Java：", java_home)
    ignore = shutil.ignore_patterns(
        "src.zip",
        "demo",
        "sample",
        "man",
        "*.pdb",
        "*.map",
        "*.diz",
    )
    shutil.copytree(java_home, bundled_dir, ignore=ignore)


def _find_java_home() -> Path | None:
    candidates: list[Path] = []
    java_home_env = os.environ.get("JAVA_HOME")
    if java_home_env:
        candidates.append(Path(java_home_env))

    candidates.extend(
        [
            Path(r"D:\app\JAVA\jdk"),
            Path(r"D:\app\tools\jdk\jdk"),
        ]
    )

    java_cmd = shutil.which("java")
    if java_cmd:
        java_bin = Path(java_cmd).resolve().parent
        candidates.append(java_bin.parent)

    for candidate in candidates:
        java_exe = candidate / "bin" / "java.exe"
        if java_exe.exists() and (candidate / "lib").exists():
            return candidate
    return None


def _remove_tree(path: Path) -> None:
    def _clear_readonly(func, failed_path, exc_info):
        try:
            os.chmod(failed_path, stat.S_IWRITE)
            func(failed_path)
        except Exception:
            raise exc_info[1]

    shutil.rmtree(path, onerror=_clear_readonly)


def _zip_directory(source_dir: Path, zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source_dir.rglob("*")):
            if path.is_dir():
                continue
            archive.write(path, path.relative_to(source_dir.parent))
        for empty_dir in ("reports", "outputs"):
            archive.writestr(f"{source_dir.name}/{empty_dir}/", "")


if __name__ == "__main__":
    raise SystemExit(main())
