import pytest, requests, allure, os

# 从环境变量获取实际端口
BASE = os.environ.get("MOCK_BASE_URL", "http://127.0.0.1:5000")

@allure.feature("接口测试 - 获取人员信息")
@allure.story("接口: /medical/common/getPersonInfo")
@allure.severity(allure.severity_level.CRITICAL)
def test_get_person_info():
    sn_list = ["222"]
    url = f"{BASE}/medical/common/getPersonInfo?sn={','.join(sn_list)}"
    resp = requests.get(url, timeout=5)
    with allure.step("验证接口响应状态码"):
        assert resp.status_code == 200, f"期望 200，但收到 {resp.status_code}，响应文本: {resp.text}"
    with allure.step("打印返回数据"):
        print(resp.json())
