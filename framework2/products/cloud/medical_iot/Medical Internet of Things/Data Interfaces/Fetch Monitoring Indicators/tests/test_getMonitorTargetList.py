#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pytest 测试 getMonitorTargetList 接口
"""
import pytest
import requests
import yaml
import os
import allure

BASE_URL = "http://127.0.0.1:5000/medical/common/getMonitorTargetList"

def load_expected_data():
    with open(os.path.join(os.path.dirname(__file__), "../response_data.yaml"), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

@allure.feature("监测目标接口")
@allure.story("获取监测目标列表")
@allure.title("验证 getMonitorTargetList 接口返回内容")
def test_get_monitor_target_list():
    expected = load_expected_data()
    response = requests.get(BASE_URL)
    result = response.json()

    with allure.step("打印接口返回内容"):
        allure.attach(str(result), name="接口响应", attachment_type=allure.attachment_type.TEXT)

    assert response.status_code == 200
    assert result["code"] == expected["code"]
    assert result["msg"] == expected["msg"]
    assert len(result["data"]) == len(expected["data"])

    # 详细字段逐项验证
    for exp_item, res_item in zip(expected["data"], result["data"]):
        assert exp_item["targetID"] == res_item["targetID"]
        assert exp_item["targetName"] == res_item["targetName"]
        assert exp_item["open"] == res_item["open"]
