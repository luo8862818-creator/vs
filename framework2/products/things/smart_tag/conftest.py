#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pytest conftest.py
- 支持原有 Python 测试脚本的 fixture
- 支持 pytest-yaml-sanmu YAML 用例的 step 路由
- BLE 状态管理和清理
- 支持 parametrize 变量替换：${变量名} → 实际值
- 支持 step 间数据传递：上一步返回值可在断言中引用
- 支持条件执行：run 参数为空时跳过 step
- 断言时字符串比较忽略大小写
"""

import pytest
import yaml
import asyncio
import logging
import sys
import os
import re
import operator
from string import Template

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.ble_controller import BLETester
from utils.ble_step_handlers import get_ble_state, reset_ble_state

# ============================================================
# 日志配置
# ============================================================
@pytest.fixture(autouse=True)
def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    file_handler = logging.FileHandler('ble_test.log', encoding='utf-8', mode='w')
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

# ============================================================
# 原有 Python 测试脚本的 fixtures
# ============================================================
@pytest.fixture(scope="session")
def test_config():
    config_path = os.path.join(os.path.dirname(__file__), "config", "test_cases.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

@pytest.fixture
async def ble_tester(test_config):
    tester = BLETester(test_config["device_config"])
    await tester.connect()
    yield tester
    await tester.disconnect()

# ============================================================
# pytest-yaml-sanmu YAML 用例支持
# ============================================================
@pytest.fixture(scope="session")
def DEVICE():
    config_path = os.path.join(os.path.dirname(__file__), "config", "test_cases.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    device_config = config.get("device_config", {})
    return {
        "smart_tag": {
            "mac": device_config.get("address", ""),
            "service_uuid": device_config.get("service_uuid", ""),
            "write_uuid": device_config.get("write_uuid", ""),
            "notify_uuid": device_config.get("notify_uuid", ""),
        }
    }

@pytest.fixture(autouse=True)
def ble_yaml_cleanup():
    reset_ble_state()
    yield
    try:
        state = get_ble_state()
        client = state.get("client")
        if client and client.is_connected:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(client.disconnect())
            else:
                loop.run_until_complete(client.disconnect())
    except Exception as e:
        logging.warning(f"BLE清理时出错: {e}")
    finally:
        reset_ble_state()

# ============================================================
# 全局缓存
# ============================================================
_param_keys_cache = {}

def _get_param_keys(yaml_path):
    if yaml_path in _param_keys_cache:
        return _param_keys_cache[yaml_path]
    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            raw = yaml.safe_load(f)
        for m in raw.get("mark", []):
            if isinstance(m, dict) and "parametrize" in m:
                keys = [k.strip() for k in m["parametrize"]["keys"].split(",")]
                _param_keys_cache[yaml_path] = keys
                return keys
    except Exception:
        pass
    _param_keys_cache[yaml_path] = []
    return []

def _extract_template_vars(item):
    test_name = item.yaml_data.test_name
    match = re.search(r"\[(.*?)\]", test_name)
    if not match:
        return {}

    vals_str = match.group(1)
    vals = re.findall(r"'([^']*)'|\b([^,]+)\b", vals_str)
    vals = [v[0] if v[0] else v[1].strip() for v in vals]

    yaml_path = str(item.path)
    keys = _get_param_keys(yaml_path)

    if keys and len(keys) == len(vals):
        return dict(zip(keys, vals))
    return {}

# ============================================================
# 断言运算符
# ============================================================
OPERATOR_MAP = {
    "eq": operator.eq,
    "ne": operator.ne,
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
    "in": lambda a, b: a in b,
    "not in": lambda a, b: a not in b,
    "is": operator.is_,
    "is not": operator.is_not,
}

# ============================================================
# Step 返回值上下文
# ============================================================
_step_context = {}

def _set_step_context(key, value):
    _step_context[key] = value

def _get_step_context():
    return _step_context

def _clear_step_context():
    _step_context.clear()

# ============================================================
# pytest-yaml-sanmu hook
# ============================================================
def pytest_yaml_run_step(item, request):
    import importlib

    current_step = item.current_step
    step_name = list(current_step.keys())[0] if current_step else None
    step_params = current_step.get(step_name, {}) if step_name else {}

    # 变量替换
    template_vars = _extract_template_vars(item)
    template_vars.update(_get_step_context())

    def replace_var(value):
        if isinstance(value, str) and "$" in value:
            return Template(value).safe_substitute(template_vars)
        elif isinstance(value, dict):
            return {k: replace_var(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [replace_var(v) for v in value]
        return value

    step_params = {k: replace_var(v) for k, v in step_params.items()}

    # 支持 run 条件：如果 run 参数为空字符串或 "False"，跳过该 step
    run_condition = step_params.pop("run", None)
    if run_condition is not None:
        if isinstance(run_condition, str):
            run_condition = run_condition.strip()
        if not run_condition or run_condition == "False":
            logging.info(f"跳过 step: {step_name} (run='{run_condition}')")
            return {"status": "skipped", "reason": f"run='{run_condition}'"}

    logging.info(f"执行 step: {step_name}, 参数: {step_params}")

    # 加载路由
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        route_config = yaml.safe_load(f)

    handler_path = route_config.get(step_name)
    if not handler_path:
        raise ValueError(f"未找到 step '{step_name}' 的 handler，请检查 config.yaml")

    module_path, func_name = handler_path.rsplit(".", 1)
    module = importlib.import_module(module_path)
    handler_func = getattr(module, func_name)

    # 执行 handler
    if asyncio.iscoroutinefunction(handler_func):
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(handler_func(**step_params))
    else:
        result = handler_func(**step_params)

    # 保存返回值到上下文
    if isinstance(result, dict):
        for k, v in result.items():
            _set_step_context(k, v)

    # 处理 expected 断言
    expected = step_params.get("expected")
    if expected and isinstance(expected, dict):
        op_name = expected.get("operator", "eq")
        expected_value = expected.get("value")
        actual_path = step_params.get("path", "")

        actual_value = result
        if actual_path and isinstance(result, dict):
            for key in actual_path.split("."):
                if isinstance(actual_value, dict):
                    actual_value = actual_value.get(key)

        op_func = OPERATOR_MAP.get(op_name)
        if op_func and actual_value is not None:
            if isinstance(actual_value, (int, float)) and isinstance(expected_value, str):
                try:
                    expected_value = type(actual_value)(expected_value)
                except ValueError:
                    pass

            # 字符串比较时忽略大小写
            if isinstance(actual_value, str) and isinstance(expected_value, str) and op_name in ("eq", "ne"):
                cmp_result = op_func(actual_value.upper(), expected_value.upper())
                assert cmp_result, (
                    f"断言失败: {actual_path}={actual_value} {op_name} {expected_value}"
                )
            else:
                assert op_func(actual_value, expected_value), (
                    f"断言失败: {actual_path}={actual_value} {op_name} {expected_value}"
                )
            logging.info(f"断言通过: {actual_path}={actual_value} {op_name} {expected_value}")

    logging.info(f"step 执行成功: {step_name}")
    return result

# ============================================================
def pytest_addoption(parser):
    parser.addoption("--device-mac", action="store", default=None, help="覆盖默认的设备MAC地址")