import requests
import pytest
import yaml
import os
import time
import allure

BASE_URL = "http://127.0.0.1:5000"
HEALTH_URL = f"{BASE_URL}/health"
ENDPOINT = f"{BASE_URL}/medical/common/getSet"

@pytest.fixture(scope="session", autouse=True)
def wait_for_mock():
    """在测试开始前等待 Mock Server 就绪（最多 15s）"""
    timeout = 15
    interval = 0.5
    elapsed = 0.0
    while elapsed < timeout:
        try:
            r = requests.get(HEALTH_URL, timeout=1)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(interval)
        elapsed += interval
    pytest.fail(f"Mock server 未在 {timeout}s 内就绪，检查 mock_server.py 是否已启动。")

@allure.feature("接口：获取设置项")
@allure.story("GET /medical/common/getSet")
def test_get_set():
    response = requests.get(ENDPOINT, timeout=5)

    with allure.step("打印响应内容（status/text）"):
        print("\n=== 响应状态码 ===", response.status_code)
        print("=== 响应文本 ===", response.text)

    assert response.status_code == 200, f"接口请求失败，返回状态码: {response.status_code}"

    # 解析 JSON
    res_json = response.json()

    # 加载期望数据
    yaml_path = os.path.join(os.path.dirname(__file__), '', 'data', 'getSet_response.yaml')
    with open(yaml_path, 'r', encoding='utf-8') as f:
        expected = yaml.safe_load(f)

    with allure.step("断言响应字段"):
        assert res_json.get("msg") == expected.get("msg")
        assert res_json.get("code") == expected.get("code")
        assert res_json.get("data", {}).get("set_name") == expected.get("data", {}).get("set_name")
        assert res_json.get("data", {}).get("set_value") == expected.get("data", {}).get("set_value")
