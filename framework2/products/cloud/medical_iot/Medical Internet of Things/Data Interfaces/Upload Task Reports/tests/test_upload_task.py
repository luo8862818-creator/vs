#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pytest 自动化测试：上传任务接口
"""

import pytest
import requests
import os

BASE_URL = "http://127.0.0.1:5000/medical/common/uploadTask"

@pytest.mark.upload
def test_upload_task(tmp_path):
    file_path = tmp_path / "蓝牙广播协议.docx"
    file_path.write_text("测试文件内容")  # 模拟上传文件

    files = {'file': open(file_path, 'rb')}
    data = {'remark': 'test002', 'sn': 'scc'}

    response = requests.post(BASE_URL, files=files, data=data)
    res_json = response.json()

    print(f"请求 URL: {BASE_URL}")
    print(f"请求参数: {data}")
    print(f"响应内容: {res_json}")

    assert response.status_code == 200
    assert res_json["msg"] == "文件上传成功"
    assert res_json["code"] == 200
