import requests
import pytest
import yaml

# 读取 mock 响应，用于断言
with open("response_data.yaml", "r", encoding="utf-8") as f:
    expected_data = yaml.safe_load(f)["export_response"]

BASE_URL = "http://127.0.0.1:5000/medical/data/export"

@pytest.mark.parametrize("data_type", ["1", "2", "3"])
def test_export_data(data_type):
    """验证导出接口返回内容正确"""
    url = f"{BASE_URL}?type={data_type}"
    response = requests.post(url)

    print(f"\n🔍 请求 URL: {url}")
    print(f"📨 状态码: {response.status_code}")
    print(f"📋 响应内容: {response.text}")

    assert response.status_code == 200
    resp_json = response.json()
    assert resp_json["code"] == expected_data["code"]
    assert ".xlsx" in resp_json["msg"]
