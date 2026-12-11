import pytest
import requests
import allure
import json

BASE_URL = "http://127.0.0.1:5000/medical/data/removePersonAlarm"


@allure.epic("医疗物联网接口")
@allure.feature("告警事件管理")
@allure.story("清除告警事件接口")
class TestRemovePersonAlarm:

    @allure.title("成功清除告警事件")
    def test_remove_alarm_success(self):
        params = {"ids": "3831,4337"}
        response = requests.get(BASE_URL, params=params)

        try:
            data = response.json()
        except json.JSONDecodeError:
            pytest.fail(f"响应不是有效的 JSON，返回内容: {response.text}")

        with allure.step("打印响应内容"):
            allure.attach(
                json.dumps(data, ensure_ascii=False, indent=2),
                name="响应JSON",
                attachment_type=allure.attachment_type.JSON
            )

        assert response.status_code == 200, f"预期状态码 200，实际为 {response.status_code}"
        assert data.get("msg") == "操作成功"
        assert data.get("code") == "200"
        assert data.get("data") is True

    @allure.title("清除不存在的告警事件ID")
    def test_remove_alarm_not_found(self):
        params = {"ids": "9999"}
        response = requests.get(BASE_URL, params=params)

        try:
            data = response.json()
        except json.JSONDecodeError:
            pytest.fail(f"响应不是有效的 JSON，返回内容: {response.text}")

        with allure.step("打印响应内容"):
            allure.attach(
                json.dumps(data, ensure_ascii=False, indent=2),
                name="响应JSON",
                attachment_type=allure.attachment_type.JSON
            )

        assert response.status_code == 404, f"预期状态码 404，实际为 {response.status_code}"
        assert data.get("code") == "404"
        # 兼容 Mock Server 中“未找到”或“不存在”的不同表述
        assert any(word in data.get("msg", "") for word in ["未找到", "不存在"])
