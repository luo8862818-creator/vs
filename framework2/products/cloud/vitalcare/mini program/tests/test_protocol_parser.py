from src.protocol.cloth_data_parser import parse_cloth_broadcast
from src.utils.failure_analysis import analyze_latest_cloth_comparison, build_failure
from src.utils.yaml_io import read_yaml


def test_parse_protocol_02_sample():
    parsed = parse_cloth_broadcast("5653020E000000aba663c6a0018402020002").to_dict()

    assert parsed["vendor_id"] == "VS"
    assert parsed["protocol_id"] == 2
    assert parsed["firmware_version"] == 14
    assert parsed["mac_suffix"] == "000000ab"
    assert parsed["timezone_id"] == 20
    assert parsed["time_synced"] == 1
    assert parsed["work_mode"] == 2
    assert parsed["temperature"] == 29.9
    assert parsed["humidity"] == 70
    assert parsed["battery_percent"] == 100
    assert parsed["activity_state"] == 0
    assert parsed["activity_count"] == 388
    assert parsed["avg_activity_intensity"] == 2
    assert parsed["current_activity_intensity"] == 2
    assert parsed["tiredness"] == 0
    assert parsed["stress"] == 2


def test_latest_cloth_failure_analysis_text():
    analysis = analyze_latest_cloth_comparison(
        case_name="mqtt_latest_demo",
        request={"body": {"userId": "2049380559466110978"}},
        response={"success": True, "result": {"temp": 25.7, "cal": 0}},
        comparisons=[
            {
                "api_field": "temp",
                "parsed_field": "temperature",
                "api_value": 25.7,
                "parsed_value": 29.9,
                "difference": 4.2,
                "tolerance": 5,
                "passed": True,
            },
            {
                "api_field": "cal",
                "parsed_field": "activity_count",
                "api_value": 0,
                "parsed_value": 388,
                "difference": 388,
                "tolerance": 5,
                "passed": False,
            },
        ]
    )

    assert analysis["conclusion"] == "未通过"
    assert analysis["owner"] == "暂不能判定是测试数据问题还是接口问题"
    assert analysis["api_name"] == "latest_cloth_data"
    assert analysis["details"]["failed_assertions"][0]["api_field"] == "cal"


def test_build_failure_contains_request_response_expected_actual():
    analysis = build_failure(
        case_name="save_user_info_invalid_body",
        api_name="save_user_info",
        conclusion="未通过",
        reason="接口响应字段 success 与断言不一致。",
        expected={"success": False},
        actual={"success": True},
        request={"body": {"tall": -1}},
        response={"success": True, "code": 200},
    )

    assert analysis["expected"] == {"success": False}
    assert analysis["actual"] == {"success": True}
    assert analysis["response"]["code"] == 200


def test_latest_cloth_compare_mapping_has_no_semantic_mismatch():
    mapping = read_yaml("data/latest_cloth_data.yaml")["compare"]

    assert "cal" not in mapping
    assert "tiredness" not in mapping
    assert mapping["activeSum"] == "activity_count"
