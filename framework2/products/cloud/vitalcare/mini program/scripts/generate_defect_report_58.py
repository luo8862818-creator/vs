from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
FAILED_PATH = ROOT / "reports" / "failed_cases_analysis.yaml"
OUTPUT_PATH = ROOT / "reports" / "bug_defects_58.md"

BASE_URL = "https://wxtest-smartclothes.vitalsilicon.com/api"

API_INFO = {
    "latest_cloth_data": ("POST", "/sleeping-bag/sys/wx/getLatestClothData", "首页服装最新数据"),
    "get_user_info": ("POST", "/sleeping-bag/user/sysUserDevice/getUserInfo", "查询个人信息"),
    "bind_dress": ("POST", "/sleeping-bag/user/sysUserDevice/bindDress", "绑定衣服"),
    "unbind_dress": ("POST", "/sleeping-bag/user/sysUserDevice/unbindDress", "解绑衣服"),
    "family_user_qrcode": ("POST", "/sleeping-bag/sys/family/getUserQRCode", "获取个人二维码"),
    "family_user_info": ("POST", "/sleeping-bag/sys/family/getUserInfo", "获取指定用户信息"),
    "family_invite_confirm": ("POST", "/sleeping-bag/sys/family/invite/confirm", "确认邀请信息"),
    "music_add_loved": ("POST", "/sleeping-bag/sys/music/addLoved", "收藏音乐"),
    "music_cancel_loved": ("POST", "/sleeping-bag/sys/music/cancelLoved", "取消收藏音乐"),
    "customer_send_suggestion": ("POST", "/sleeping-bag/customer/sendSuggestion", "提交用户建议"),
    "setting_update_sensitivity": ("POST", "/sleeping-bag/setting/sbSetting/updateSensitivity", "保存灵敏度"),
    "setting_get_sensitivity": ("POST", "/sleeping-bag/setting/sbSetting/getSensitivity", "查询灵敏度"),
    "module_list": ("GET", "/sleeping-bag/sys/module/list", "模块列表"),
    "parse_history_data": ("POST", "/sleeping-bag/sys/wx/parseHistoryDate", "解析历史数据"),
    "latest_cloth_data_with_bcg": ("POST", "/sleeping-bag/sys/wx/getLatestClothDataWithBcg", "最新首页服装数据含BCG"),
    "history_temp_sweat_chart_dress": ("GET", "/sleeping-bag/history/getTempSweatHistoryChartDress", "温湿度历史曲线"),
    "history_exercise_amount": ("GET", "/sleeping-bag/history/getExerciseAmount", "运动量历史"),
    "history_alarm_overview_dress": ("GET", "/sleeping-bag/history/alarmOverviewDress", "报警总览"),
    "history_stress_tired_chart_dress": ("GET", "/sleeping-bag/history/getStressTiredHistoryChartDress", "压力疲劳历史曲线"),
    "history_hr_resp": ("GET", "/sleeping-bag/history/getHrAndResp", "心率呼吸历史"),
    "sleep_history": ("GET", "/sleeping-bag/sys/sleep/getSleepHistory", "睡眠历史"),
    "sleep_history_by_duration": ("GET", "/sleeping-bag/sys/sleep/getSleepHistoryByDuration", "按周期查询睡眠历史"),
    "ai_sleep_report_v2": ("POST", "/sleeping-bag/sys/sleep/ai/get-report-v2", "AI生成睡眠报告V2"),
    "latest_history_time": ("POST", "/sleeping-bag/sys/wx/getLatestTime", "获取最新的历史数据时间戳"),
    "parse_bcg_history_data": ("POST", "/sleeping-bag/sys/bcg/parseHistoryData", "解析BCG历史数据"),
}


def fix_text(value: Any) -> Any:
    if isinstance(value, str):
        try:
            repaired = value.encode("gb18030").decode("utf-8")
        except UnicodeError:
            return value
        return repaired if repaired else value
    if isinstance(value, list):
        return [fix_text(item) for item in value]
    if isinstance(value, dict):
        return {fix_text(key): fix_text(item) for key, item in value.items()}
    return value


def dump_yaml(value: Any, limit: int = 1600) -> str:
    text = yaml.safe_dump(fix_text(value), allow_unicode=True, sort_keys=False).strip()
    if len(text) > limit:
        return text[:limit] + "\n...（内容过长已截断，完整内容见 reports/failed_cases_analysis.yaml）"
    return text


def request_params(request: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key in ("query", "body", "token", "auth"):
        if key in request:
            result[key] = request[key]
    return result or request


def summarize_result(result: Any) -> Any:
    if result is None:
        return None
    if isinstance(result, list):
        sample = result[:2]
        return {"type": "list", "length": len(result), "sample": sample}
    if isinstance(result, dict):
        summary: dict[str, Any] = {"type": "dict", "keys": list(result.keys())}
        for key, value in result.items():
            if isinstance(value, list):
                summary[f"{key}_length"] = len(value)
                if value:
                    summary[f"{key}_sample"] = value[:2]
            elif isinstance(value, dict):
                summary[f"{key}_keys"] = list(value.keys())
            elif key in {"userId", "mac", "mac1", "mac2", "score", "sleepDuration", "turns", "bodyMove", "sensitivity"}:
                summary[key] = value
        return summary
    return result


def response_summary(response: Any) -> Any:
    if not isinstance(response, dict):
        return response
    data = {key: response.get(key) for key in ("success", "message", "code", "timestamp") if key in response}
    data["result"] = summarize_result(response.get("result"))
    return data


def case_reason(case_name: str) -> str:
    rules = [
        ("missing_user_id", "缺少 userId 的反向用例，预期接口应返回失败。"),
        ("empty_user_id", "userId 为空的反向用例，预期接口应返回失败。"),
        ("invalid_user_id", "userId 非法/不存在的反向用例，预期接口应返回失败。"),
        ("missing_type", "缺少 type 的反向用例，预期接口应返回失败。"),
        ("invalid_type", "type 非法的反向用例，预期接口应返回失败。"),
        ("missing_zone_id", "缺少 zoneId 的反向用例，预期接口应返回失败。"),
        ("missing_day_start", "缺少 dayStart 的反向用例，预期接口应返回失败。"),
        ("invalid_day_start", "dayStart 日期格式错误的反向用例，预期接口应返回失败。"),
        ("invalid_duration", "duration 参数非法的反向用例，预期接口应返回失败。"),
        ("missing_date_start", "缺少 dateStart 的反向用例，预期接口应返回失败。"),
        ("invalid_date_start", "dateStart 日期格式错误的反向用例，预期接口应返回失败。"),
        ("missing_date_end", "缺少 dateEnd 的反向用例，预期接口应返回失败。"),
        ("date_start_after_date_end", "dateStart 晚于 dateEnd 的反向用例，预期接口应返回失败。"),
        ("too_long_content", "content 超长的反向用例，预期接口应返回失败。"),
        ("invalid_pic_url", "图片地址非法的反向用例，预期接口应返回失败。"),
        ("empty_contact", "联系方式为空的反向用例，预期接口应返回失败。"),
        ("missing_size", "二维码宽高缺失的反向用例，预期接口应返回失败且提示参数错误。"),
        ("invalid_size", "二维码宽高非法的反向用例，预期接口应返回失败且提示参数错误。"),
        ("success", "正向用例，预期接口应返回成功。"),
    ]
    for key, text in rules:
        if key in case_name:
            return text
    return "接口返回与当前用例预期不一致。"


def defect_title(item: dict[str, Any]) -> str:
    api = str(item.get("api_name"))
    case_name = str(item.get("case_name"))
    _, _, api_name = API_INFO.get(api, ("", "", api))
    expected = item.get("expected")
    actual = item.get("actual")

    if api == "latest_cloth_data":
        return "MQTT 上报后首页最新服装数据与协议解析值不一致"
    if api == "parse_history_data":
        return "解析历史数据接口返回 partial write，历史数据写入失败"
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.get("success") is False and actual.get("success") is True:
            return f"{api_name}异常参数未拦截，接口仍返回成功"
        if expected.get("success") is True and actual.get("success") is False:
            return f"{api_name}正向用例返回失败"
        if "message" in expected and "message" in actual:
            return f"{api_name}返回 message 与预期不一致"
    if "message_contains" in str(expected):
        return f"{api_name}返回 message 未包含预期提示"
    return f"{api_name}接口返回与预期不一致"


def main() -> None:
    raw = yaml.safe_load(FAILED_PATH.read_text(encoding="utf-8")) or {}
    failed_cases = raw.get("failed_cases", [])

    lines = [
        "# 失败用例缺陷整理",
        "",
        f"来源：`{FAILED_PATH.relative_to(ROOT)}`",
        f"失败用例数量：{len(failed_cases)}",
        "",
        "说明：每条缺陷包含标题、URL、请求参数、预期结果、实际返回和未通过原因。实际返回中的 `result` 做了摘要，完整响应可查看原始失败分析文件。",
        "",
    ]

    for index, original in enumerate(failed_cases, start=1):
        item = fix_text(original)
        api = str(item.get("api_name"))
        case_name = str(item.get("case_name"))
        method, path, _api_name = API_INFO.get(api, ("", "", api))
        url = f"{BASE_URL}{path}" if path else "未配置 URL，请按接口文档补充"
        request = request_params(item.get("request") or {})
        expected = item.get("expected")
        actual_response = response_summary(item.get("response"))

        lines.extend(
            [
                f"## BUG-{index:02d} {defect_title(item)}",
                "",
                f"- 用例名称：`{case_name}`",
                f"- 接口名称：`{api}`",
                f"- 请求方式：`{method or '未知'}`",
                f"- 接口 URL：`{url}`",
                f"- 用例含义：{case_reason(case_name)}",
                "",
                "### 请求参数",
                "```yaml",
                dump_yaml(request, 2200),
                "```",
                "",
                "### 预期结果",
                "```yaml",
                dump_yaml(expected, 1200),
                "```",
                "",
                "### 实际返回",
                "```yaml",
                dump_yaml(actual_response, 2200),
                "```",
                "",
                "### 未通过原因",
                f"- {fix_text(item.get('reason'))}",
            ]
        )

        if item.get("actual") is not None:
            lines.extend(
                [
                    "- 断言差异：",
                    "```yaml",
                    dump_yaml({"expected": item.get("expected"), "actual": item.get("actual")}, 1200),
                    "```",
                ]
            )

        details = item.get("details")
        if api == "latest_cloth_data" and isinstance(details, dict):
            lines.extend(
                [
                    "- 字段差异：",
                    "```yaml",
                    dump_yaml(details.get("failed_assertions"), 1600),
                    "```",
                ]
            )
        lines.append("")

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8-sig")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
