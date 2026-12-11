# -*- coding: utf-8 -*-
"""
算法DLL统一配置

更换新版DLL时只需修改 DLL_FILE_NAME 一行, 以下位置自动生效:
  - core/api/vs_dll_api.py            (VSAlgorithmApi 默认加载路径)
  - tests/test_dll/test_dll.py        (底层裸DLL测试)
  - tests/test_dll/audit_dll_vs_doc.py (DLL导出 vs 文档审计)
"""
import os

# 项目根目录: core/api -> core -> 项目根
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DLL_DIR = os.path.join(PROJECT_ROOT, "libs")

# ===== 更换DLL时只改这一行 =====
DLL_FILE_NAME = "libvs_bcg_alg_v1_1_14_20261022_for_test.dll"

DLL_PATH = os.path.join(DLL_DIR, DLL_FILE_NAME)

# 运行期实际加载的镜像路径。默认即 DLL_PATH, 用例隔离时会临时指向独立的DLL拷贝
_current_dll_path = DLL_PATH


def get_dll_path():
    """获取当前实际加载的DLL路径（VSAlgorithmApi创建实例时调用）。"""
    return _current_dll_path


def set_dll_path(path):
    """切换当前加载的DLL镜像（供用例级状态隔离使用）。"""
    global _current_dll_path
    _current_dll_path = path


def reset_dll_path():
    """恢复为配置中的标准DLL路径。"""
    set_dll_path(DLL_PATH)
