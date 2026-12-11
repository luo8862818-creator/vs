import requests
import pytest
import allure
import json

@allure.feature("获取任务列表接口")
class TestGetTaskList:

    @allure.story("验证接口返回成功")
    def test_get_task_list(self):
        url = "http://127.0.0.1:5000/medical/common/getTaskList"
        params = {"sn": "saf"}
        response = requests.get(url, params=params)

        with allure.step("打印响应信息"):
            allure.attach(json.dumps(response.json(), ensure_ascii=False, indent=2),
                          name="接口响应", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        assert response.json()["code"] == 200
        assert response.json()["msg"] == "操作成功"
        assert response.json()["data"][0]["sn"] == "saf"
