# -*- coding: utf-8 -*-
"""
全局 DLL 路径/版本统一配置(唯一入口)

业务封装(core/api/vs_dll_api.py)与所有 DLL 测试脚本(tests/test_dll/*)
统一从这里获取 DLL 绝对路径, 与当前工作目录无关。

切换算法库版本: 只改下面的 DLL_NAME, 或用环境变量 TEST_DLL_NAME 覆盖。
"""
import os

# 项目根目录 (core/api/dll_config.py -> core/api -> core -> 项目根)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

# 算法库目录
DLL_DIR = os.path.join(PROJECT_ROOT, "libs")

# 算法库 DLL 文件名(切换版本只需改这里)
# 可选值(见 libs/ 目录):
#   libcalorie_alg_python_V1.2.36.dll    —— 当前测试版本
#   libcalorie_alg_python_V1.2.35.dll
#   libcalorie_alg_python.dll            —— 不带版本号
#   libcalorie_alg_for_python.dll         —— 另一命名风格
DLL_NAME = "libcalorie_alg_python_V1.2.37.dll"

# 环境变量可覆盖, 方便 CI/临时测试
#   set TEST_DLL_NAME=libcalorie_alg_python.dll
DLL_NAME = os.environ.get("TEST_DLL_NAME", DLL_NAME)

# DLL 完整绝对路径
DLL_PATH = os.path.join(DLL_DIR, DLL_NAME)
