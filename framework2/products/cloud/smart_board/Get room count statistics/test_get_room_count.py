import requests
import pytest
import allure


BASE_URL = "http://127.0.0.1:5000"


@allure.feature("房间数量统计信息接口")
class TestGetRoomCount:

    @allure.story("获取房间数量统计信息")
    def test_get_room_count(self):
        url = f"{BASE_URL}/vs/show/get-room-count"
        response = requests.post(url)

        with allure.step("验证返回状态码"):
            assert response.status_code == 200

        json_data = response.json()
        with allure.step("打印完整返回数据"):
            allure.attach(str(json_data), name="响应数据", attachment_type=allure.attachment_type.JSON)

        with allure.step("验证返回的第一个房间数据"):
            first_room = json_data[0]
            assert first_room["roomId"] == "2109"
            assert first_room["mapId"] == "map1"
            assert first_room["num"] == 10
