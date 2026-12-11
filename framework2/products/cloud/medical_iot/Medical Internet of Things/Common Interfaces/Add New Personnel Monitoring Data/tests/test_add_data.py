#!/usr/bin/env python3
"""
接口自动化测试 - /medical/data/add
"""
import pytest
import requests
import yaml
import os
import allure

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "mock_server", "data")

with open(os.path.join(DATA_DIR, "request_data.yaml"), "r", encoding="utf-8") as f:
    request_data = yaml.safe_load(f)

with open(os.path.join(DATA_DIR, "response_data.yaml"), "r", encoding="utf-8") as f:
    expected_response = yaml.safe_load(f)


@allure.feature("医疗接口测试")
@allure.story("添加设备数据")
@allure.title("POST /medical/data/add 接口测试")
def test_add_data():
    url = "http://127.0.0.1:5000/medical/data/add"
    with allure.step("发送 POST 请求"):
        response = requests.post(url, json=request_data)

    with allure.step("验证响应状态码"):
        assert response.status_code == 200

    resp_json = response.json()
    with allure.step("打印响应内容"):
        allure.attach(str(resp_json), name="响应内容", attachment_type=allure.attachment_type.TEXT)

    with allure.step("断言返回值"):
        assert resp_json == expected_response
