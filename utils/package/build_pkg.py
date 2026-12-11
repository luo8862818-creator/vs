#!/usr/bin/env python3
"""
PyInstaller 打包脚本：将测试运行器打包成独立的 Windows 可执行文件
核心功能：
1. 自动检测和收集 pytest 插件及其依赖
2. 处理动态导入和隐藏导入
3. 创建包含所有测试代码和配置的运行时包
4. 编译业务代码为 .pyc 字节码（保护源码），保留必要文件为源码
"""
import importlib.metadata as metadata
import importlib.util
import subprocess
import sys
import shutil
import zipfile
import py_compile
import yaml
from importlib.util import cache_from_source
from pathlib import Path

# 项目根目录（build_pkg.py 所在目录）
ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "build_pkg.yml"

def load_build_config() -> dict:
    """加载打包配置文件。

    如果配置文件不存在，则使用默认值。
    """
    if not CONFIG_PATH.exists():
        print(f"Warning: build config not found: {CONFIG_PATH}. Using defaults.")
        return {}

    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}
    #
BUILD_CONFIG = load_build_config()

def get_config_list(key: str, default: list[str]) -> list[str]:
    """从配置中读取列表值，并返回默认列表作为回退。
        - 肯定是要配的，缺省暂时留着
    """
    value = BUILD_CONFIG.get(key)
    if value is None:
        return list(default)
    if not isinstance(value, list):
        raise TypeError(f"Expected list for build config key '{key}', got {type(value).__name__}")
    return [str(item) for item in value]
    #
def pytest11_plugins() -> set:
    """
    获取所有 pytest 插件
    
    pytest 插件通过 entry_points 机制注册：
    - group="pytest11" 表示这是 pytest 插件
    - ep.value 是插件的导入路径（如 "pytest_html"）
    
    返回：所有已安装的 pytest 插件名称集合
    """
    plugins = set()
    for dist in metadata.distributions():  # 遍历所有已安装的 Python 包
        for ep in dist.entry_points:       # 遍历包的入口点
            if ep.group == "pytest11":     # 筛选 pytest 插件
                plugins.add(ep.value)      # 添加插件导入路径
    return plugins
    #
def package_installed(name: str) -> bool:
    """
    检查指定的包是否已安装
    
    使用 importlib.util.find_spec() 查找包规范
    如果找到，说明包已安装；否则返回 False
    """
    return importlib.util.find_spec(name) is not None
    #
def collect_packages() -> list[str]:
    """
    收集需要完整打包的第三方包
    
    为什么要完整打包？
    - PyInstaller 默认只打包被直接 import 的模块
    - 但 pytest 插件、数据文件、模板等可能通过动态方式加载
    - 使用 --collect-all 确保这些包的所有文件都被包含
    
    收集策略：
    1. 所有 pytest 插件（通过 pytest11 入口点）
    2. 常用但可能被遗漏的包（jinja2, allure, allure_pytest）
    """
    packages = set()
    
    # 添加所有 pytest 插件（提取顶级包名）
    for plugin in pytest11_plugins():
        # 如 "pytest_html.plugin" -> "pytest_html"
        packages.add(plugin.split(".", 1)[0])
    
    # 手动添加可能被遗漏的关键包
    for pkg in get_config_list("collect_packages", []):
        if package_installed(pkg):
            packages.add(pkg)
    
    return sorted(packages)
    #
def copy_metadata_packages() -> list[str]:
    """
    收集需要复制元数据的包
    
    某些包在运行时需要访问自己的元数据（版本信息、入口点等）
    PyInstaller 的 --copy-metadata 参数会将这些包的 .dist-info 目录打包
    
    收集策略：
    1. 所有提供 pytest 插件的包（需要保留插件注册信息）
    2. allure_pytest（需要保留元数据）
    """
    names = set()
    
    # 遍历所有包，找出提供 pytest 插件的
    for dist in metadata.distributions():
        if any(ep.group == "pytest11" for ep in dist.entry_points):
            if dist.metadata["Name"]:
                names.add(dist.metadata["Name"])
    
    # 添加额外需要复制元数据的包
    for dist_name in get_config_list("copy_metadata_packages", []):
        if dist_name not in names:
            names.add(dist_name)
    
    return sorted(names)
    #
def repo_root() -> Path:
    """
    获取 Git 仓库根目录
    
    假设目录结构：
    project_root/
        .venv/
        tests/          <- 测试代码
        src/            <- 业务代码
        build_tools/    <- 构建脚本目录（包含 build_pkg.py）
            build_pkg.py
            build.ps1
            sync_requirements.py
        
    ROOT 是 build_tools/，需要向上两级到达项目根目录
    """
    return ROOT.parent.parent
    #
def copy_runtime_tree(src: Path, dst: Path, preserve_modules: set = None) -> None:
    """
    复制运行时文件树，对 Python 源码进行编译保护
    
    功能说明：
    - 将 src 目录下的文件复制到 dst 目录
    - 对 .py 文件编译成 .pyc 字节码（放在 __pycache__ 旁），不复制源码
    - 特殊文件保留为源码：
      * __init__.py: Python 需要它来识别包
      * conftest.py: pytest 需要它来发现 fixture
      * preserve_modules 中指定的模块
    
    参数：
        src: 源目录
        dst: 目标目录
        preserve_modules: 需要保留为源码的模块名集合
    
    为什么保留某些模块为源码？
    - conftest.py: pytest 动态加载，需要源码中的 fixture 定义
    - __init__.py: Python 包识别机制需要
    - 特定模块: 可能使用了 __file__、inspect 等依赖源码路径的功能
    """
    if preserve_modules is None:
        preserve_modules = set()
    
    # 跳过不需要复制的目录
    skip_dirs = {"package", ".venv", "build", "dist", "__pycache__"}
    
    for path in src.rglob("*"):
        # 跳过不需要的目录
        if any(part in skip_dirs for part in path.parts):
            continue
        
        if path.is_dir():
            continue
        
        # 计算相对路径和目标父目录
        rel = path.relative_to(src)
        dest_parent = dst / rel.parent
        dest_parent.mkdir(parents=True, exist_ok=True)

        # 判断是否需要保留为源码
        should_preserve = (
            path.name in ("__init__.py", "conftest.py") or
            path.stem in preserve_modules
        )
        
        if path.suffix == ".py" and not should_preserve:
            # 编译为 .pyc 字节码（隐藏源码）
            dest_path = dest_parent / f"{path.stem}.pyc"
            py_compile.compile(str(path), cfile=str(dest_path), doraise=True)
        else:
            # 直接复制文件（保留源码）
            shutil.copy2(path, dest_parent / path.name)
    #
def build_release_bundle() -> None:
    """
    构建完整的发布包
    
    流程：
    1. 验证 PyInstaller 生成的 exe 是否存在
    2. 创建临时打包目录
    3. 复制 exe 文件
    4. 复制项目中的关键文件（编译业务代码为 .pyc，保留必要文件为源码）
    5. 打包成 ZIP 压缩包
    6. 清理临时目录
    """
    if '~': # 1. 验证 exe 文件存在
        exe_path = ROOT / "dist" / "test_runner.exe"
        if not exe_path.exists():
            raise FileNotFoundError(f"Expected PyInstaller output missing: {exe_path}")
        #
    if '~': # 2. 创建临时打包目录
        bundle_root = ROOT / "dist" / "full_package"
        if bundle_root.exists():
            shutil.rmtree(bundle_root)
        bundle_root.mkdir(parents=True)
        #
    if '~': # 3. 复制 exe 文件
        shutil.copy2(exe_path, bundle_root / exe_path.name)
        #
    if '~': # 4. 复制项目文件
        root = repo_root()
        preserve_modules = set(get_config_list("preserve_modules", []))
        
        # 复制根目录下的关键文件
        for item in get_config_list("root_files", []):
            src = root / item
            if src.exists():
                if src.is_dir():
                    # 目录则递归复制（编译 .py 文件）
                    copy_runtime_tree(src, bundle_root / item, preserve_modules)
                else:
                    # 文件则直接复制
                    shutil.copy2(src, bundle_root / item)

        # 复制项目核心目录（编译业务代码为 .pyc）
        for folder in get_config_list("root_dirs", []):
            src = root / folder
            if src.exists():
                copy_runtime_tree(src, bundle_root / folder, preserve_modules)
        #
    if '~': # 5. 打包为 ZIP 压缩包
        bundle_zip = ROOT / "dist" / "test_runner_bundle.zip"
        if bundle_zip.exists():
            bundle_zip.unlink()

        with zipfile.ZipFile(bundle_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(bundle_root.rglob("*")):
                zf.write(path, path.relative_to(bundle_root))
        #
    if '~': # 6. 清理临时目录
        shutil.rmtree(bundle_root)
        #
    if '~': # 7. 输出统计信息
        bundle_size_mb = bundle_zip.stat().st_size // (1024*1024)
        print("✓ Created full runtime bundle:", bundle_zip)
        print("✓ Bundle size:", bundle_size_mb, "MB")
        print("  Kept as source for compatibility: __init__.py, conftest.py, framework1.py, sanmu.py, errcode.py, global_var.py")
        print("  Business/test code: compiled to .pyc (source code hidden)")
    #
def build_pyinstaller() -> None:
    """
    执行 PyInstaller 打包的核心函数
    """

    if '~': # 构建 PyInstaller 命令 
        cmd = [
            sys.executable, "-m", "PyInstaller",    # 使用当前 Python 的 PyInstaller 模块
            "--noconfirm",                          # 覆盖输出目录而不询问
            "--onefile",                            # 打包成单文件 exe
            "--name", "test_runner"                 # 输出文件名
        ]
        
        # 添加隐藏导入（强制包含这些包）
        if '~': 
            hidden_imports = set(pytest11_plugins())

            for hidden in get_config_list("hidden_imports", []):
                if package_installed(hidden):
                    hidden_imports.add(hidden)
            
            for hidden in sorted(hidden_imports):
                cmd.extend(["--hidden-import", hidden])

        # 添加 --collect-all 参数（完整打包这些包及其所有子模块/数据）
        for package in collect_packages():
            cmd.extend(["--collect-all", package])

        # 添加 --copy-metadata 参数（复制包的元数据）
        for dist_name in copy_metadata_packages():
            cmd.extend(["--copy-metadata", dist_name])

        # 指定要打包的入口脚本
        cmd.append("test_runner.py")
        #
    if '~': # 执行 PyInstaller 命令 
        print("Running PyInstaller:", " ".join(cmd))
        subprocess.check_call(cmd, cwd=ROOT)
    
    build_release_bundle() # 打包完成后，创建运行时包

if __name__ == "__main__":
    build_pyinstaller()
