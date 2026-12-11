# -*- coding: utf-8 -*-
"""
tests/test_dll 目录级夹具

为单接口边界/契约校验用例提供一个已初始化的真实 DLL 封装实例。
- 走真实 DLL（与新项目思想一致，不使用 mock）
- DLL 缺失时整组用例 skip，而不是在收集阶段报错
"""
import os
import sys

import pytest

# 项目根目录加入 sys.path，保证可导入 core 包
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, _PROJECT_ROOT)

from core.api.vs_dll_api import VSAlgorithmDll  # noqa: E402

DLL_PATH = os.path.join(_PROJECT_ROOT, "libs", "libstatus_alg_v1.2.24.dll")


@pytest.fixture(scope="session")
def contract_alg():
    """加载并初始化状态算法 DLL，返回封装实例；DLL 缺失时 skip。"""
    if not os.path.exists(DLL_PATH):
        pytest.skip(f"DLL 文件不存在: {DLL_PATH}")

    alg = VSAlgorithmDll(DLL_PATH)
    alg.init_alg()
    return alg
