from __future__ import annotations

import allure
import pytest
import time
import yaml

from src.api.bind_dress import BindDressApi
from src.api.dress import DressApi
from src.api.latest_cloth_data import LatestClothDataApi
from src.api.login import LoginApi
from src.mqtt.roundtrip import MqttRoundTripClient
from src.protocol.cloth_data_parser import parse_cloth_broadcast
from src.utils.failure_analysis import analyze_latest_cloth_comparison, format_failure_message
from src.utils.output import save_case_outputs
from src.utils.yaml_io import read_yaml


MQTT_CASES = read_yaml("data/mqtt_cloth_cases.yaml")["cases"]
LATEST_DATA = read_yaml("data/latest_cloth_data.yaml")


def _to_yaml_block(payload) -> str:
    return yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, width=140).rstrip()


def _attach_markdown(name: str, content: str) -> None:
    attachment_type = getattr(allure.attachment_type, "MARKDOWN", allure.attachment_type.TEXT)
    allure.attach(content, name=name, attachment_type=attachment_type)


def _brief_response(response: dict) -> dict:
    brief = {key: response.get(key) for key in ("success", "message", "code", "timestamp") if key in response}
    result = response.get("result")
    if isinstance(result, dict):
        brief["result_keys"] = list(result.keys())
    elif isinstance(result, list):
        brief["result_count"] = len(result)
        if result:
            brief["first_result"] = result[0]
    elif result is not None:
        brief["result"] = result
    return brief


def _failure_point_text(analysis: dict) -> str:
    details = analysis.get("details") or {}
    failed = details.get("failed_assertions") if isinstance(details, dict) else None
    if failed:
        return "\n".join(
            [
                f"- 字段 `{item.get('api_field')}` 不一致：期望 `{item.get('expected_from_mqtt_parse')}`，实际 `{item.get('actual_from_api_response')}`，差值 `{item.get('difference')}`，容差 `{item.get('tolerance')}`。"
                for item in failed
            ]
        )
    return str(analysis.get("reason") or "接口返回与断言不一致。")


def _attach_latest_cloth_summary(
    config, case_name: str, latest_request: dict, latest_response: dict, comparisons: list[dict]
) -> None:
    url = f"{config['http']['base_url'].rstrip('/')}{LatestClothDataApi.path}"
    markdown = "\n".join(
        [
            "# 接口摘要",
            "",
            f"- 用例：`{case_name}`",
            "- 中文名称：服装标签广播数据上报后查询最新首页数据",
            "- 用例文件：`tests/test_mqtt_latest_cloth_data.py`",
            "- 接口：`latest_cloth_data`",
            "- 请求方式：`POST`",
            f"- URL：`{url}`",
            "",
            "## 请求参数",
            "```yaml",
            _to_yaml_block(latest_request),
            "```",
            "",
            "## 响应摘要",
            "```yaml",
            _to_yaml_block(_brief_response(latest_response)),
            "```",
            "",
            "## 字段对比",
            "```yaml",
            _to_yaml_block(comparisons),
            "```",
            "",
            "## 完整响应",
            "```yaml",
            _to_yaml_block(latest_response),
            "```",
        ]
    )
    _attach_markdown("接口摘要 - latest_cloth_data", markdown)


def _attach_latest_cloth_assertion(comparisons: list[dict]) -> None:
    markdown = "\n".join(
        [
            "# 断言摘要",
            "",
            "- 中文名称：服装标签广播数据上报后查询最新首页数据",
            "- 用例文件：`tests/test_mqtt_latest_cloth_data.py`",
            "- 断言：`success=true`，并按字段映射比较 MQTT 解析值与最新首页数据",
            "",
            "## 我的断言",
            "```yaml",
            _to_yaml_block(
                {
                    "success": True,
                    "compare_tolerance": LATEST_DATA.get("compare_tolerance", 0),
                    "field_mapping": LATEST_DATA["compare"],
                }
            ),
            "```",
            "",
            "## 实际对比",
            "```yaml",
            _to_yaml_block(comparisons),
            "```",
        ]
    )
    _attach_markdown("断言摘要 - latest_cloth_data", markdown)


def _latest_result_snapshot(response: dict) -> dict:
    result = response.get("result") or {}
    return {
        key: result.get(key)
        for key in (
            "userId",
            "mac",
            "macGb",
            "temp",
            "sweat",
            "state",
            "activeSum",
            "stress",
            "electricQuantity",
            "comfort",
            "time",
            "timeStamp",
        )
    }


def _poll_latest_until_match(
    latest_api: LatestClothDataApi,
    token: str,
    latest_request: dict,
    parsed: dict,
    poll_seconds: int,
    poll_interval_seconds: int,
) -> dict:
    deadline = time.time() + max(int(poll_seconds), 0)
    poll_interval_seconds = max(int(poll_interval_seconds), 1)
    poll_results = []
    matched_response = None
    matched_comparisons = None

    while True:
        response = latest_api.get_latest(
            token=token,
            query=latest_request["query"],
            body=latest_request["body"],
        )
        comparisons = _compare_result(
            response.get("result") or {},
            parsed,
            LATEST_DATA["compare"],
            tolerance=LATEST_DATA.get("compare_tolerance", 0),
        )
        passed = response.get("success") is True and all(item["passed"] for item in comparisons)
        poll_results.append(
            {
                "poll_no": len(poll_results) + 1,
                "passed": passed,
                "response_summary": _brief_response(response),
                "result_snapshot": _latest_result_snapshot(response),
                "comparisons": comparisons,
            }
        )
        if passed:
            matched_response = response
            matched_comparisons = comparisons
            break
        if time.time() >= deadline:
            break
        time.sleep(min(poll_interval_seconds, max(deadline - time.time(), 0)))

    final_poll = poll_results[-1] if poll_results else {}
    return {
        "matched": matched_response is not None,
        "poll_seconds": poll_seconds,
        "poll_interval_seconds": poll_interval_seconds,
        "poll_count": len(poll_results),
        "poll_results": poll_results,
        "matched_response": matched_response,
        "matched_comparisons": matched_comparisons,
        "final_response_summary": _brief_response(matched_response) if matched_response else final_poll.get("response_summary"),
        "final_result_snapshot": _latest_result_snapshot(matched_response) if matched_response else final_poll.get("result_snapshot"),
        "final_comparisons": matched_comparisons or final_poll.get("comparisons", []),
    }


def _normalize_mac(value) -> str:
    return str(value or "").replace(":", "").replace("-", "").lower()


def _contains_mac(value, expected_mac: str) -> bool:
    if isinstance(value, dict):
        return any(_contains_mac(child, expected_mac) for child in value.values())
    if isinstance(value, list):
        return any(_contains_mac(child, expected_mac) for child in value)
    return _normalize_mac(value) == expected_mac


def _is_bound_response(response: dict, expected_mac: str) -> bool:
    return _contains_mac(response.get("result"), expected_mac)


def _ensure_mqtt_device_bound(config, token: str, case: dict) -> dict:
    user_id = case["message"]["device"]
    expected_mac = _normalize_mac(case["message"]["mac"])
    dress_api = DressApi(
        config["http"]["base_url"],
        timeout=config["http"]["timeout"],
        token_header=config["http"]["token_header"],
        tenant_id=config["http"].get("tenant_id"),
    )
    bind_api = BindDressApi(
        config["http"]["base_url"],
        timeout=config["http"]["timeout"],
        token_header=config["http"]["token_header"],
        tenant_id=config["http"].get("tenant_id"),
    )

    list_request = {"id": user_id}
    before_response = dress_api.list(token, list_request)
    if _is_bound_response(before_response, expected_mac):
        payload = {
            "status": "already_bound",
            "expected_mac": expected_mac,
            "list_request": list_request,
            "list_response": before_response,
        }
        allure.attach(_to_yaml_block(payload), name="MQTT 前置设备绑定检查", attachment_type=allure.attachment_type.YAML)
        return payload

    bind_request = {
        "mac": [expected_mac],
        "userId": user_id,
        "name": "MQTT测试服装",
        "idx": 10,
        "lang": "CN",
    }
    bind_response = bind_api.bind(token, bind_request)
    bind_success = bind_response.get("success") is True or "已绑定" in str(bind_response.get("message", ""))
    after_response = dress_api.list(token, list_request)
    verified = _is_bound_response(after_response, expected_mac)

    payload = {
        "status": "bound_now" if bind_success and verified else "bind_failed_or_not_verified",
        "expected_mac": expected_mac,
        "list_before": {"request": list_request, "response": before_response},
        "bind": {"request": bind_request, "response": bind_response},
        "list_after": {"request": list_request, "response": after_response},
    }
    allure.attach(_to_yaml_block(payload), name="MQTT 前置设备绑定检查", attachment_type=allure.attachment_type.YAML)

    if not bind_success or not verified:
        analysis = {
            "case_name": case["name"],
            "api_name": "bind_dress",
            "conclusion": "未通过",
            "owner": "测试数据或绑定接口待确认",
            "reason": "MQTT 上报前置绑定失败，用户未绑定目标 mac，且自动绑定后未在设备列表中查询到该 mac。",
            "expected": {"device_list_contains_mac": expected_mac},
            "actual": {
                "bind_success": bind_success,
                "device_list_contains_mac_after_bind": verified,
                "bind_response": bind_response,
            },
            "suggestion": "请确认该 mac 是否允许绑定、是否已被其他用户绑定、idx/name/lang 是否符合绑定接口要求。",
            "request": payload,
            "response": after_response,
            "details": payload,
        }
        _attach_failure_summary(analysis)
        setattr(test_mqtt_publish_then_query_latest_cloth_data, "_failure_analysis", analysis)
        pytest.fail(format_failure_message(analysis))

    return payload


def _assert_latest_response_mac(case: dict, latest_response: dict) -> None:
    expected_mac = _normalize_mac(case["message"].get("mac"))
    result = latest_response.get("result") or {}
    actual_candidates = [_normalize_mac(result.get("mac")), _normalize_mac(result.get("macGb"))]
    if expected_mac not in actual_candidates:
        analysis = {
            "case_name": case["name"],
            "api_name": "latest_cloth_data",
            "conclusion": "未通过",
            "owner": "测试数据或接口处理待确认",
            "reason": "首页最新数据返回的 mac/macGb 与 MQTT 上报设备 mac 不一致。",
            "expected": {"result.mac 或 result.macGb": expected_mac},
            "actual": {"result.mac": result.get("mac"), "result.macGb": result.get("macGb")},
            "suggestion": "先确认该用户是否已绑定 MQTT 上报 mac；如果未绑定，接口不会刷新为该设备数据，应更换已绑定 mac 或先执行绑定流程。",
            "request": {
                "mqtt_message": case["message"],
                "latest_cloth_data_user": (latest_response.get("result") or {}).get("userId"),
            },
            "response": latest_response,
            "details": {
                "expected_mqtt_mac_normalized": expected_mac,
                "actual_candidates_normalized": actual_candidates,
            },
        }
        _attach_failure_summary(analysis)
        setattr(test_mqtt_publish_then_query_latest_cloth_data, "_failure_analysis", analysis)
        pytest.fail(format_failure_message(analysis))


def _attach_failure_summary(analysis: dict) -> None:
    markdown = "\n".join(
        [
            "# 首页最新服装数据 - MQTT 上报后接口返回值与解析值不一致",
            "",
            f"- 用例：`{analysis.get('case_name')}`",
            "- 中文名称：首页最新服装数据 - MQTT 上报后接口返回值与解析值不一致",
            "- 用例文件：`tests/test_mqtt_latest_cloth_data.py`",
            f"- 接口：`{analysis.get('api_name')}`",
            "- 用例含义：MQTT 上报服装标签广播数据后，查询首页最新数据，接口返回字段应与 MQTT 解析值一致。",
            f"- 失败原因：{analysis.get('reason')}",
            "",
            "## 请求参数",
            "```yaml",
            _to_yaml_block(analysis.get("request")),
            "```",
            "",
            "## 预期结果",
            "```yaml",
            _to_yaml_block(analysis.get("expected")),
            "```",
            "",
            "## 实际返回摘要",
            "```yaml",
            _to_yaml_block(_brief_response(analysis.get("response") or {})),
            "```",
            "",
            "## 未通过点",
            _failure_point_text(analysis),
            "",
            "## 字段差异详情",
            "```yaml",
            _to_yaml_block(analysis.get("details")),
            "```",
        ]
    )
    _attach_markdown("失败摘要", markdown)


def _fail_no_matching_mqtt_message(case: dict, mqtt_publish: dict, mqtt_subscribe: dict, received_result: dict) -> None:
    analysis = {
        "case_name": case["name"],
        "api_name": "mqtt_publish_subscribe",
        "conclusion": "未通过",
        "owner": "测试数据、topic 或服务端 MQTT 消费待确认",
        "reason": "MQTT 发布后未在订阅 topic 中收到 device/mac/data 完全匹配的回推消息。",
        "expected": {
            "subscribe_topic": mqtt_subscribe["topic"],
            "payload_contains": mqtt_publish["message"],
        },
        "actual": {
            "matched": received_result.get("matched"),
            "all_message_count": received_result.get("all_message_count"),
        },
        "suggestion": "请确认服务端是否消费 WXTEST_BROADCAST，并回推到 WXTTEST_SUBSCRIBE/{userId}；如果回推 payload 格式不同，请按实际格式调整匹配规则。",
        "request": {
            "publish": mqtt_publish,
            "subscribe": mqtt_subscribe,
        },
        "response": received_result,
        "details": received_result,
    }
    _attach_failure_summary(analysis)
    setattr(test_mqtt_publish_then_query_latest_cloth_data, "_failure_analysis", analysis)
    pytest.fail(format_failure_message(analysis))


@pytest.mark.live
@pytest.mark.parametrize("case", MQTT_CASES, ids=[case["name"] for case in MQTT_CASES])
def test_mqtt_publish_then_query_latest_cloth_data(config, case):
    mqtt_client = MqttRoundTripClient(config["mqtt"])

    login_api = LoginApi(config["http"]["base_url"], timeout=config["http"]["timeout"])
    login_request = LATEST_DATA["login_case"]
    login_response = login_api.login(login_request)
    token = login_api.extract_token(login_response)
    binding_check = _ensure_mqtt_device_bound(config, token, case)

    mqtt_publish = {
        "topic": case.get("publish_topic") or config["mqtt"]["publish_topic"],
        "message": case["message"],
    }
    mqtt_subscribe = {
        "topic": case.get("subscribe_topic") or config["mqtt"]["subscribe_topic"],
        "wait_seconds": int(config["mqtt"]["wait_message_seconds"]),
    }
    latest_api = LatestClothDataApi(
        config["http"]["base_url"],
        timeout=config["http"]["timeout"],
        token_header=config["http"]["token_header"],
    )
    latest_request = LATEST_DATA["request"]
    before_latest_response = latest_api.get_latest(
        token=token,
        query=latest_request["query"],
        body=latest_request["body"],
    )

    received_result = mqtt_client.publish_and_wait(
        publish_topic=mqtt_publish["topic"],
        subscribe_topic=mqtt_subscribe["topic"],
        message=mqtt_publish["message"],
        wait_seconds=mqtt_subscribe["wait_seconds"],
    )
    allure.attach(
        _to_yaml_block({"publish": mqtt_publish, "subscribe": mqtt_subscribe, "received": received_result}),
        name="MQTT 发布与订阅数据",
        attachment_type=allure.attachment_type.YAML,
    )

    parsed = parse_cloth_broadcast(case["message"]["data"]).to_dict()
    for key, value in case.get("expect", {}).items():
        assert parsed[key] == value

    poll_result = _poll_latest_until_match(
        latest_api=latest_api,
        token=token,
        latest_request=latest_request,
        parsed=parsed,
        poll_seconds=int(config["mqtt"].get("latest_poll_seconds", 30)),
        poll_interval_seconds=int(config["mqtt"].get("latest_poll_interval_seconds", 3)),
    )
    latest_response = poll_result.get("matched_response") or latest_api.get_latest(
        token=token,
        query=latest_request["query"],
        body=latest_request["body"],
    )

    _assert_latest_response_mac(case, latest_response)

    comparisons = poll_result.get("matched_comparisons") or _compare_result(
        latest_response.get("result") or {},
        parsed,
        LATEST_DATA["compare"],
        tolerance=LATEST_DATA.get("compare_tolerance", 0),
    )

    output_dir = save_case_outputs(
        case["name"],
        {
            "mqtt": {
                "publish": mqtt_publish,
                "subscribe": mqtt_subscribe,
                "received": received_result,
            },
            "binding_check": binding_check,
            "parsed_data": parsed,
            "before_latest_cloth_data": {
                "method": "POST",
                "url": f"{config['http']['base_url'].rstrip('/')}{LatestClothDataApi.path}",
                "request": latest_request,
                "response": before_latest_response,
            },
            "latest_poll": poll_result,
            "login": {
                "method": "POST",
                "url": f"{config['http']['base_url'].rstrip('/')}{LoginApi.path}",
                "request": login_request,
                "response": login_response,
            },
            "latest_cloth_data": {
                "method": "POST",
                "url": f"{config['http']['base_url'].rstrip('/')}{LatestClothDataApi.path}",
                "request": latest_request,
                "response": latest_response,
            },
            "comparisons": comparisons,
        },
    )
    for output_file in output_dir.glob("*.yaml"):
        allure.attach.file(str(output_file), name=output_file.name, attachment_type=allure.attachment_type.YAML)
    _attach_latest_cloth_summary(config, case["name"], latest_request, latest_response, comparisons)
    _attach_latest_cloth_assertion(comparisons)

    assert latest_response.get("success") is True
    failed = [item for item in comparisons if not item["passed"]]
    if failed:
        analysis = analyze_latest_cloth_comparison(
            case_name=case["name"],
            request={"query": latest_request["query"], "body": latest_request["body"]},
            response=latest_response,
            comparisons=comparisons,
        )
        _attach_failure_summary(analysis)
        setattr(test_mqtt_publish_then_query_latest_cloth_data, "_failure_analysis", analysis)
        pytest.fail(format_failure_message(analysis))


def _compare_result(api_result: dict, parsed: dict, mapping: dict[str, str], tolerance: float = 0) -> list[dict]:
    comparisons = []
    for api_field, parsed_field in mapping.items():
        actual = api_result.get(api_field)
        expected = parsed.get(parsed_field)
        passed, difference = _compare_values(actual, expected, tolerance)
        comparisons.append(
            {
                "api_field": api_field,
                "parsed_field": parsed_field,
                "api_value": actual,
                "parsed_value": expected,
                "difference": difference,
                "tolerance": tolerance if difference is not None else None,
                "passed": passed,
            }
        )
    return comparisons


def _compare_values(actual, expected, tolerance: float) -> tuple[bool, float | None]:
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        difference = abs(float(actual) - float(expected))
        return difference <= float(tolerance), difference
    return actual == expected, None
