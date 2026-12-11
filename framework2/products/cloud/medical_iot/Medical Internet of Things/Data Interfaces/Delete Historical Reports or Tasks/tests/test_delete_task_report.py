import pytest
import requests
import logging
import allure

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
BASE_URL = "http://127.0.0.1:5000"

@allure.feature("医疗接口自动化测试")
@allure.story("删除任务报告接口")
class TestDeleteTaskReport:

    @allure.title("验证删除任务报告接口返回成功")
    @pytest.mark.parametrize("params", [
        {"id": "86", "fileUrl": "/static/122/V1.0.6二维码(1).jpg"}
    ])
    def test_delete_task_report(self, params):
        url = f"{BASE_URL}/medical/common/deleteTaskReport"
        logging.info(f"请求URL: {url}")
        logging.info(f"请求参数: {params}")

        with allure.step("发送GET请求"):
            response = requests.get(url, params=params)
            logging.info(f"响应状态码: {response.status_code}")
            logging.info(f"响应内容: {response.text}")

        with allure.step("断言接口返回结果"):
            assert response.status_code == 200
            res_json = response.json()
            assert res_json["code"] == 200
            assert res_json["msg"] == "操作成功"
            assert res_json["data"] is True
