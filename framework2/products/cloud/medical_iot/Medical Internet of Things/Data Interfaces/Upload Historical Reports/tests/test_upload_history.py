#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
接口测试 - 上传历史报告
"""
import os
import requests
import allure
import pytest

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("历史报告上传接口")
@allure.story("上传文件并验证返回结果")
@allure.title("测试 /medical/common/uploadHistoryReport 接口")
def test_upload_history_report():
    url = f"{BASE_URL}/medical/common/uploadHistoryReport"

    # 模拟上传文件
    test_file_path = os.path.join(os.path.dirname(__file__), "历史.jpg")
    with open(test_file_path, "wb") as f:
        f.write(b"fake image data")  # 创建一个假的文件内容

    files = {"file": open(test_file_path, "rb")}
    data = {"sn": "122"}

    with allure.step("发送POST请求上传文件"):
        response = requests.post(url, files=files, data=data)
        print("响应状态码：", response.status_code)
        print("响应内容：", response.json())

    with allure.step("断言响应结果"):
        assert response.status_code == 200
        assert response.json()["msg"] == "文件上传成功"
        assert response.json()["code"] == 200

    # 清理文件
    files["file"].close()
    os.remove(test_file_path)
