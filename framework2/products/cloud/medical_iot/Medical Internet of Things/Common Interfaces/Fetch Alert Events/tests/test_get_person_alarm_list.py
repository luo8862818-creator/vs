import requests
import pytest
import allure
import json

BASE_URL = "http://127.0.0.1:8899"

@allure.feature("获取人员告警列表接口")
class TestGetPersonAlarmList:

    @allure.story("成功获取告警列表")
    def test_get_person_alarm_list(self):
        url = f"{BASE_URL}/medical/data/getPersonAlarmList"
        headers = {"Content-Type": "application/json"}

        with allure.step("发送 GET 请求"):
            response = requests.get(url, headers=headers)
            print(f"=== 请求 URL === {url}")
            print(f"=== 响应状态码 === {response.status_code}")
            print(f"=== 响应内容 === {response.text}")

        with allure.step("断言状态码为200"):
            assert response.status_code == 200

        with allure.step("解析响应JSON"):
            resp_json = response.json()
            allure.attach(json.dumps(resp_json, indent=4, ensure_ascii=False), "响应JSON", allure.attachment_type.JSON)
            assert resp_json["code"] == 200
            assert resp_json["msg"] == "操作成功"

        with allure.step("验证数据字段完整性"):
            for person in resp_json["data"]:
                assert "id" in person
                assert "name" in person
                assert "hr" in person
                print(f"告警人员: {person['name']} | 心率: {person['hr']} | 等级: {person['level']}")
