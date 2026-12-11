from __future__ import annotations

from typing import Any


def build_failure(
    *,
    case_name: str,
    api_name: str,
    conclusion: str,
    reason: str,
    expected: Any = None,
    actual: Any = None,
    owner: str = "暂不能判定",
    suggestion: str = "请查看本条失败的接口响应、断言期望和实际值。",
    request: Any = None,
    response: Any = None,
    details: Any = None,
) -> dict[str, Any]:
    return {
        "case_name": case_name,
        "api_name": api_name,
        "conclusion": conclusion,
        "owner": owner,
        "reason": reason,
        "expected": expected,
        "actual": actual,
        "suggestion": suggestion,
        "request": request,
        "response": response,
        "details": details,
    }


def analyze_latest_cloth_comparison(
    *,
    case_name: str,
    request: Any,
    response: Any,
    comparisons: list[dict[str, Any]],
) -> dict[str, Any]:
    failed = [item for item in comparisons if not item["passed"]]
    return build_failure(
        case_name=case_name,
        api_name="latest_cloth_data",
        conclusion="未通过",
        owner="暂不能判定是测试数据问题还是接口问题",
        reason="首页查询接口返回值与 MQTT data 解析值不一致，且下面字段超过容差。",
        expected="MQTT data 解析后的字段值，数值字段允许误差 <= tolerance",
        actual="首页查询接口 response.result 中对应字段值",
        suggestion="先确认 MQTT 消息是否已被服务端消费并刷新到最新数据；如果已刷新，再排查服务端落库、查询逻辑或字段映射。",
        request=request,
        response=response,
        details={
            "failed_assertions": [
                {
                    "api_field": item["api_field"],
                    "parsed_field": item["parsed_field"],
                    "expected_from_mqtt_parse": item["parsed_value"],
                    "actual_from_api_response": item["api_value"],
                    "difference": item["difference"],
                    "tolerance": item["tolerance"],
                    "passed": item["passed"],
                }
                for item in failed
            ],
            "all_comparisons": comparisons,
        },
    )


def format_failure_message(analysis: dict[str, Any]) -> str:
    return f"用例：{analysis.get('case_name')}；接口：{analysis.get('api_name')}；原因：{analysis.get('reason')}"
