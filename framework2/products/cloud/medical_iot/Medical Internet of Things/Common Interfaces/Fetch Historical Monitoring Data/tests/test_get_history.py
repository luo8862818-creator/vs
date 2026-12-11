# tests/test_get_history.py
import requests
import json
import allure

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("获取历史数据接口")
class TestGetHistory:

    @allure.story("正常请求")
    def test_get_history_success(self):
        params = {
            "sn": "1111",
            "startTime": "1648582552000",
            "endTime": "1948582553001"
        }
        url = f"{BASE_URL}/medical/data/getHistory"
        response = requests.get(url, params=params, timeout=5)

        allure.attach(url, "请求URL", allure.attachment_type.TEXT)
        allure.attach(json.dumps(params, indent=2, ensure_ascii=False), "请求参数", allure.attachment_type.JSON)
        allure.attach(response.text, "响应内容", allure.attachment_type.JSON)

        assert response.status_code == 200, f"Expected 200 but got {response.status_code}. body: {response.text}"
        res_json = response.json()
        assert res_json.get("code") == 200
        assert "data" in res_json
