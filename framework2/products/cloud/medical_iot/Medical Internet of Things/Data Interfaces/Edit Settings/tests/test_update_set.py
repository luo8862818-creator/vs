import pytest
import requests
import allure

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("公共接口")
@allure.story("更新设置接口 /medical/common/updateSet")
@allure.title("验证更新设置接口返回成功")
def test_update_set():
    url = f"{BASE_URL}/medical/common/updateSet"
    params = {"value": 1}

    with allure.step("发送 GET 请求"):
        response = requests.get(url, params=params)
        allure.attach(str(response.text), name="响应内容", attachment_type=allure.attachment_type.TEXT)

    with allure.step("断言状态码"):
        assert response.status_code == 200, f"返回状态码错误：{response.status_code}"

    data = response.json()
    with allure.step("断言响应体"):
        assert data["msg"] == "操作成功"
        assert data["code"] == 200
        assert data["data"] is True

    allure.attach(str(data), name="验证后的响应数据", attachment_type=allure.attachment_type.TEXT)
