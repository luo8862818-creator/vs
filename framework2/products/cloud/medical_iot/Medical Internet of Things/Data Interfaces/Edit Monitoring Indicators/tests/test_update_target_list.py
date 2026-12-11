import requests
import pytest
import yaml
import os
import allure

BASE_URL = "http://127.0.0.1:5000"
DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "monitor_target_list.yaml")


@allure.feature("更新监测目标接口")
@allure.story("接口返回验证")
def test_update_monitor_target_list():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        yaml_data = yaml.safe_load(f)

    expected_response = yaml_data["response"]
    payload = yaml_data["targets"]

    with allure.step("发送 POST 请求"):
        response = requests.post(f"{BASE_URL}/medical/common/updateMonitorTargetList", json=payload)

    with allure.step("验证 HTTP 状态码"):
        assert response.status_code == 200

    with allure.step("打印接口响应"):
        allure.attach(response.text, name="Response Body", attachment_type=allure.attachment_type.JSON)
        print("响应内容：", response.json())

    with allure.step("验证返回内容"):
        res_json = response.json()
        assert res_json["code"] == expected_response["code"]
        assert res_json["msg"] == expected_response["msg"]
        assert res_json["data"] == expected_response["data"]
