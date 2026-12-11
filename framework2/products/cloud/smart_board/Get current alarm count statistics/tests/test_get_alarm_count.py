import requests, json, os
import pytest
import allure

BASE_URL = os.environ.get("MOCK_BASE_URL", "http://127.0.0.1:5000")

@allure.title("3.1.5 获取当前告警数量统计信息 - 基本校验")
def test_get_alarm_count_basic():
    url = BASE_URL + "/vs/show/get-alarm-count"
    with allure.step(f"POST {url} 请求并打印响应"):
        resp = requests.post(url, timeout=5)
        print("==== REQUEST ====")
        print("POST", url)
        print("==== RESPONSE ====")
        print("status_code:", resp.status_code)
        print("headers:", resp.headers)
        allure.attach(resp.text, name="response_body", attachment_type=allure.attachment_type.JSON)
        assert resp.status_code == 200, f"期望200, 实际{resp.status_code}"

    data = resp.json()
    with allure.step("验证返回是列表并且至少包含一个房间对象"):
        assert isinstance(data, list), "返回数据不是列表"
        assert len(data) > 0, "返回列表为空"
        print("房间数量:", len(data))
        allure.attach(json.dumps({"room_count": len(data)}, ensure_ascii=False, indent=2),
                      name="room_count", attachment_type=allure.attachment_type.JSON)

    problematic = []
    for idx, room in enumerate(data):
        with allure.step(f"检查房间 #{idx} (roomId={room.get('roomId')})"):
            print(f"Room #{idx} -> mapId={room.get('mapId')}, roomId={room.get('roomId')}, num={room.get('num')}")
            for fld in ("mapId","roomId","num","width","height"):
                if fld not in room:
                    problematic.append({"idx": idx, "missing": fld})
                    print(f"缺失字段: {fld} in room #{idx}")
            p = room.get("personData", [])
            if p and isinstance(p, list):
                for pi, person in enumerate(p):
                    if "name" not in person or "sn" not in person:
                        problematic.append({"idx": idx, "person_index": pi, "person": person})
                        print(f"personData 问题: room #{idx} person #{pi} -> {person}")

    allure.attach(json.dumps(problematic, ensure_ascii=False, indent=2), name="problems",
                  attachment_type=allure.attachment_type.JSON)
    assert not problematic, f"返回数据存在不完整项: {problematic}"

@allure.title("3.1.5 获取当前告警数量统计信息 - 断言告警级别范围")
def test_alarm_levels_range():
    url = BASE_URL + "/vs/show/get-alarm-count"
    resp = requests.post(url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    levels = []
    for room in data:
        for p in room.get("personData", []):
            if "level" in p:
                levels.append(p["level"])
    print("发现的告警等级:", levels)
    allure.attach(json.dumps({"levels": levels}, ensure_ascii=False, indent=2),
                  name="levels", attachment_type=allure.attachment_type.JSON)
    for lv in levels:
        assert 1 <= int(lv) <= 5, f"告警等级超出预期范围: {lv}"
