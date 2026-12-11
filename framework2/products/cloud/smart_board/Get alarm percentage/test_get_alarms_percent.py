import requests
import allure
import pytest

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("告警占比接口测试")
class TestGetAlarmsPercent:

    @allure.story("验证接口返回结构和数据")
    def test_get_alarms_percent(self):
        url = f"{BASE_URL}/vs/show/get-alarms-percent"
        with allure.step("发送 POST 请求"):
            response = requests.post(url)
            allure.attach(response.text, "响应内容", allure.attachment_type.JSON)

        with allure.step("检查响应状态码"):
            assert response.status_code == 200

        with allure.step("解析 JSON 数据"):
            data = response.json()
            assert isinstance(data, list)

        with allure.step("检查告警占比字段"):
            expected_names = ["Ⅰ级预警", "Ⅱ级预警", "Ⅲ级预警"]
            actual_names = [item["name"] for item in data]
            allure.attach(str(actual_names), "返回的告警等级")
            assert actual_names == expected_names

            expected_values = [0, 0, 100]
            actual_values = [item["value"] for item in data]
            allure.attach(str(actual_values), "返回的占比数值")
            assert actual_values == expected_values
