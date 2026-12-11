# tests/test_get_all_room_status.py
import os
import time
import json
import requests
import allure
import pytest

BASE_URL = os.environ.get("MOCK_SERVER_URL", "http://127.0.0.1:8000")

@pytest.fixture(scope="session")
def endpoint():
    return f"{BASE_URL}/vs/show/get-all-room-status"

@allure.feature("3.1.4 获取所有房间状态")
@allure.story("接口返回结构与样例一致")
def test_get_all_room_status(endpoint):
    with allure.step(f"POST {endpoint} 并获取响应"):
        resp = requests.post(endpoint, timeout=10)
        # print details to stdout so tests show them
        print("HTTP status:", resp.status_code)
        print("Response headers:", resp.headers)
        # Put response body into allure attachment and also print a pretty version
        try:
            body = resp.json()
            pretty_body = json.dumps(body, ensure_ascii=False, indent=2)
        except Exception:
            body = resp.text
            pretty_body = body

        print("Response body:", pretty_body)
        allure.attach(pretty_body, name="response_body", attachment_type=allure.attachment_type.JSON)

    with allure.step("断言 HTTP 状态码为 200"):
        assert resp.status_code == 200, f"期望 200, 实际 {resp.status_code}"

    with allure.step("断言返回为 JSON 列表且含至少一个房间"):
        assert isinstance(body, list), "返回不是列表"
        assert len(body) >= 1, "返回列表为空"

    # Several content checks (more can be added)
    with allure.step("检查第一个房间包含 roomId、mapId、num 字段"):
        first = body[0]
        assert "roomId" in first, "缺少 roomId"
        assert "mapId" in first, "缺少 mapId"
        assert "num" in first, "缺少 num"
        # print extracted
        print("第一个房间 roomId,mapId,num:", first.get("roomId"), first.get("mapId"), first.get("num"))

    # check personData structure if exists
    with allure.step("若 personData 非空，则验证 personData 中字段"):
        if first.get("personData"):
            p = first["personData"][0]
            # allow flexible keys but check typical ones
            assert "name" in p or "sn" in p, "personData 中既没有 name 也没有 sn"
            print("第一个房间第一个人员：", p)

    # Add a soft 'print all roomIds' as a debugging output
    with allure.step("打印所有 roomId"):
        room_ids = [r.get("roomId") for r in body]
        print("roomIds:", room_ids)
        allure.attach(json.dumps(room_ids, ensure_ascii=False), name="room_ids", attachment_type=allure.attachment_type.JSON)
