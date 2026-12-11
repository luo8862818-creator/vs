import requests
import pytest
import allure

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("获取人员信息列表接口")
@allure.story("正常请求")
def test_get_person_info_list():
    url = f"{BASE_URL}/medical/data/getPersonInfoList?sn=1111"
    with allure.step("发送 GET 请求"):
        response = requests.get(url)
        allure.attach(url, "请求URL", allure.attachment_type.TEXT)
        allure.attach(str(response.status_code), "HTTP状态码", allure.attachment_type.TEXT)
        allure.attach(response.text, "响应内容", allure.attachment_type.JSON)

    with allure.step("断言响应状态码为 200"):
        assert response.status_code == 200

    json_data = response.json()
    with allure.step("验证响应结构与数据"):
        assert json_data["code"] == 200
        assert json_data["msg"] == "操作成功"
        assert isinstance(json_data["data"], list)
        allure.attach(str(json_data["data"][0]), "第一条人员数据", allure.attachment_type.JSON)
