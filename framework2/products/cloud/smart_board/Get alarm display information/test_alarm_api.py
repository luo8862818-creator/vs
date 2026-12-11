import requests
import allure

BASE_URL = "http://127.0.0.1:5000"

@allure.feature("获取告警显示信息接口")
class TestAlarmAPI:

    @allure.story("成功获取告警数据")
    def test_get_alarms(self):
        url = f"{BASE_URL}/vs/show/all-person-alarms"
        response = requests.post(url)

        with allure.step("检查状态码"):
            assert response.status_code == 200

        with allure.step("解析返回数据"):
            data = response.json()
            allure.attach(str(data), "返回数据", allure.attachment_type.JSON)

        with allure.step("检查返回结构"):
            assert isinstance(data, list)
            assert "mapId" in data[0]
            assert "personData" in data[0]

        # 遍历每个房间的人员数据
        for room in data:
            room_id = room.get("roomId", "未知")
            map_id = room.get("mapId", "未知")
            persons = room.get("personData", [])

            if persons:
                for p in persons:
                    name = p.get("name", "未知")
                    level = p.get("level", "无等级")
                    reason = p.get("warnReason", "无原因")
                    reason_msg = p.get("warnReasonMsg", "无描述")

                    with allure.step(f"房间 {room_id} / {map_id} - 人员 {name}"):
                        detail = (
                            f"姓名: {name}\n"
                            f"房间: {room_id}\n"
                            f"告警等级: {level}\n"
                            f"告警原因: {reason}\n"
                            f"原因描述: {reason_msg}\n"
                        )
                        allure.attach(detail, f"{name} 告警详情", allure.attachment_type.TEXT)
