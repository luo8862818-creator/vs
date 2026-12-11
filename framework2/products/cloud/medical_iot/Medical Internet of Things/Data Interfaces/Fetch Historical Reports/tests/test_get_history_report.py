# -*- coding: utf-8 -*-
import requests
import pytest
import allure
import time

BASE_URL = "http://127.0.0.1:5000"


@allure.feature("医疗数据接口")
@allure.story("历史报告查询接口")
@allure.title("验证 getHistoryReport 接口返回正确（sn=222）")
def test_get_history_report():
    url = f"{BASE_URL}/medical/common/getHistoryReport"
    params = {"sn": "222"}

    with allure.step("发送 GET 请求并记录请求信息"):
        start = time.time()
        response = requests.get(url, params=params, timeout=5)
        elapsed = time.time() - start
        req_info = f"GET {url} params={params} elapsed={elapsed:.3f}s"
        allure.attach(req_info, "请求信息", allure.attachment_type.TEXT)
        allure.attach(response.text, "响应原文", allure.attachment_type.TEXT)

    with allure.step("校验 HTTP 状态码"):
        assert response.status_code == 200, f"期望200，实际 {response.status_code}"

    with allure.step("解析 JSON 并校验关键字段"):
        js = response.json()
        assert isinstance(js, dict), "响应不是JSON对象"
        assert js.get("code") == 200, f"响应code错误: {js.get('code')}"
        data = js.get("data") or {}
        assert data.get("sn") == "222", f"sn字段不匹配: {data.get('sn')}"
        # 更多字段断言
        assert "fileName" in data and data["fileName"], "缺少 fileName"
        assert "fileUrl" in data and data["fileUrl"], "缺少 fileUrl"

        allure.attach(str(js), "解析后的JSON", allure.attachment_type.JSON)
