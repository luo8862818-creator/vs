from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
FAILED_PATH = ROOT / "reports" / "failed_cases_analysis.yaml"
OUTPUT_PATH = ROOT / "reports" / "bug_params_clear.md"
OUTPUT_PATH_V2 = ROOT / "reports" / "bug_params_clear_v2_with_case_type.md"

URL_MAP = {
    "parse_history_data": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/wx/parseHistoryDate",
    "latest_cloth_data_with_bcg": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/wx/getLatestClothDataWithBcg",
    "history_temp_sweat_chart_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getTempSweatHistoryChartDress",
    "history_exercise_amount": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getExerciseAmount",
    "history_alarm_overview_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/alarmOverviewDress",
    "history_stress_tired_chart_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getStressTiredHistoryChartDress",
    "history_hr_resp": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getHrAndResp",
    "sleep_history": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/sleep/getSleepHistory",
    "sleep_history_by_duration": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/sleep/getSleepHistoryByDuration",
}

METHOD_MAP = {
    "parse_history_data": "POST",
    "latest_cloth_data_with_bcg": "POST",
    "history_temp_sweat_chart_dress": "GET",
    "history_exercise_amount": "GET",
    "history_alarm_overview_dress": "GET",
    "history_stress_tired_chart_dress": "GET",
    "history_hr_resp": "GET",
    "sleep_history": "GET",
    "sleep_history_by_duration": "GET",
}


def dump(value: Any, limit: int = 1200) -> str:
    text = yaml.safe_dump(value, allow_unicode=True, sort_keys=False).strip()
    if len(text) > limit:
        return text[:limit] + "\n...（内容过长已截断，完整内容见 reports/failed_cases_analysis.yaml）"
    return text


def request_params(request: dict[str, Any]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if request.get("query") is not None:
        data["query"] = request.get("query")
    if request.get("body") is not None:
        data["body"] = request.get("body")
    if request.get("token") is not None:
        data["token"] = request.get("token")
    if request.get("auth") is not None:
        data["auth"] = request.get("auth")
    return data or request


def response_key(response: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(response, dict):
        return {"raw": response}
    data = {key: response.get(key) for key in ("success", "message", "code", "timestamp") if key in response}
    result = response.get("result")
    if isinstance(result, dict):
        data["result_keys"] = list(result.keys())
        data["result"] = result
    elif isinstance(result, list):
        data["result_type"] = "list"
        data["result_length"] = len(result)
        data["result_sample"] = result[:2]
    else:
        data["result"] = result
    return data


def defect_title(item: dict[str, Any]) -> str:
    api = item.get("api_name")
    case = str(item.get("case_name"))
    expected = item.get("expected")
    actual = item.get("actual")
    if isinstance(expected, dict) and expected.get("success") is False:
        if isinstance(actual, dict) and actual.get("success") is True:
            return f"{case_type(item)}未拦截，接口仍返回成功"
    if "alarm_overview" in case and "success" in case:
        return "报警总览正向用例返回字段与文档不一致"
    if "stress_tired" in case and "success" in case:
        return "压力疲劳历史正向用例返回字段名与断言不一致"
    return "接口返回与断言不一致"


def case_type(item: dict[str, Any]) -> str:
    case = str(item.get("case_name") or "")
    api = str(item.get("api_name") or "")

    if "missing_user_id" in case:
        return "缺少 userId 反向用例"
    if "invalid_user_id" in case:
        return "无效/不存在 userId 反向用例"
    if "missing_zone_id" in case:
        return "缺少 zoneId 反向用例"
    if "missing_day_start" in case or "missing_date_start" in case:
        return "缺少开始日期反向用例"
    if "missing_date_end" in case:
        return "缺少结束日期反向用例"
    if "invalid_day_start" in case or "invalid_date_start" in case:
        return "日期格式错误反向用例"
    if "invalid_duration" in case:
        return "duration 非法枚举值反向用例"
    if "date_start_after_date_end" in case:
        return "开始日期晚于结束日期反向用例"
    if "duration_week_invalid" in case:
        return "当天睡眠接口 duration=week 反向用例"
    if "day_invalid" in case:
        return "睡眠汇总接口 duration=day 反向用例"
    if "no_token" in case:
        return "未携带 token 鉴权反向用例"
    if "wrong_token" in case:
        return "错误 token 鉴权反向用例"
    if api == "history_alarm_overview_dress" and "success" in case:
        return "报警总览正向字段校验用例"
    if api == "history_stress_tired_chart_dress" and "success" in case:
        return "压力疲劳历史正向字段校验用例"
    if "success" in case:
        return "正向字段完整性校验用例"
    return "接口返回断言用例"


def failed_reason(item: dict[str, Any]) -> str:
    expected = item.get("expected")
    actual = item.get("actual")
    if isinstance(expected, dict) and isinstance(actual, dict):
        if expected.get("success") is False and actual.get("success") is True:
            return "用例传的是异常参数，断言应失败；但接口实际 success=true，所以未通过。"
    reason = str(item.get("reason") or "")
    if "数组" in reason or "结构" in reason:
        return "接口虽然返回成功，但 result 字段结构、字段名或数组内容不符合断言。"
    return reason or "接口实际返回与断言不一致。"


def why_expected(item: dict[str, Any]) -> str:
    case = str(item.get("case_name") or "")
    api = str(item.get("api_name") or "")
    expected = item.get("expected")

    if isinstance(expected, dict) and expected.get("success") is False:
        if "missing_user_id" in case:
            return "这个断言写 false，是因为这条用例是“缺少 userId”的反向用例。userId 是必填参数，接口应该拦截并返回失败。"
        if "invalid_user_id" in case:
            return "这个断言写 false，是因为这条用例是“无效/不存在 userId”的反向用例。用户不存在时接口不应该按成功查询处理。"
        if "missing_zone_id" in case:
            return "这个断言写 false，是因为这条用例是“缺少 zoneId”的反向用例。zoneId 是必填参数，接口应该返回参数错误。"
        if "missing_day_start" in case or "missing_date_start" in case:
            return "这个断言写 false，是因为这条用例是“缺少开始日期”的反向用例。日期参数缺失时接口应该返回失败。"
        if "missing_date_end" in case:
            return "这个断言写 false，是因为这条用例是“缺少结束日期”的反向用例。dateEnd 是该接口必填参数，缺失应返回失败。"
        if "invalid_day_start" in case or "invalid_date_start" in case:
            return "这个断言写 false，是因为这条用例是“日期格式错误”的反向用例。文档要求 yyyy-MM-dd 或 yyyy-MM，这里传了非法格式，接口应该返回失败。"
        if "invalid_duration" in case:
            return "这个断言写 false，是因为这条用例是“duration 非法枚举值”的反向用例。duration 只允许文档定义的 day/week/month/year 范围，非法值应返回失败。"
        if "date_start_after_date_end" in case:
            return "这个断言写 false，是因为这条用例是“开始日期晚于结束日期”的反向用例。日期区间倒置时接口应该返回失败。"
        if "duration_week_invalid" in case:
            return "这个断言写 false，是因为当天睡眠历史接口只支持 duration=day，这里传 week 是反向用例，接口应该返回失败。"
        if "day_invalid" in case:
            return "这个断言写 false，是因为该睡眠汇总接口只支持 week/month/year，这里传 day 是反向用例，接口应该返回失败。"
        if "no_token" in case:
            return "这个断言写 false，是因为这条用例是“未携带 token”的鉴权反向用例。无 token 请求应该被拦截。"
        if "wrong_token" in case:
            return "这个断言写 false，是因为这条用例是“错误 token”的鉴权反向用例。错误 token 请求应该被拦截。"
        return "这个断言写 false，是因为这条用例是反向用例，入参不符合接口文档要求，接口应该返回失败。"

    if api == "history_alarm_overview_dress":
        return "这个断言检查报警总览字段，是因为文档要求 result 数组每项包含 time、temp、sweat、status，且报警数值不能为负数。"
    if api == "history_stress_tired_chart_dress":
        return "这个断言检查压力/疲劳折线字段，是因为文档要求 result 中有 stress 和 tiredness 两组折线数组，每项包含 dateTime/value。"
    if "success" in case:
        return "这个断言是正向用例字段完整性校验，接口成功时 result 结构和字段应与文档一致。"
    return "这个断言来自当前 YAML 用例的 expected 配置，用来校验接口实际返回是否符合文档需求。"


def main() -> None:
    data = yaml.safe_load(FAILED_PATH.read_text(encoding="utf-8")) or {}
    failed_cases = data.get("failed_cases", [])

    lines = [
        "# Bug 参数清晰版",
        "",
        f"- 失败用例总数：{len(failed_cases)}",
        "- 用途：每条都列出接口 URL、请求参数、断言、实际返回，方便直接提 bug。",
        "",
    ]

    for index, item in enumerate(failed_cases, start=1):
        api = item.get("api_name", "unknown")
        request = item.get("request") or {}
        response = item.get("response") or {}
        lines.extend(
            [
                f"## BUG-{index:02d} {defect_title(item)}",
                "",
                f"- 用例名称：`{item.get('case_name')}`",
                f"- 用例类型：{case_type(item)}",
                f"- 接口名称：`{api}`",
                f"- 请求方式：`{METHOD_MAP.get(api, '未配置')}`",
                f"- 接口 URL：`{URL_MAP.get(api, '未配置')}`",
                "",
                "### 1. 请求参数",
                "```yaml",
                dump(request_params(request), 1400),
                "```",
                "",
                "### 2. 我的断言/期望",
                "```yaml",
                dump(item.get("expected"), 1000),
                "```",
                "",
                "### 2.1 为什么这样断言",
                why_expected(item),
                "",
                "### 3. 接口实际返回",
                "```yaml",
                dump(response_key(response), 1800),
                "```",
                "",
                "### 4. 为什么失败",
                failed_reason(item),
                "",
            ]
        )
        details = item.get("details")
        if details:
            lines.extend(["### 5. 具体差异", "```yaml", dump(details, 1600), "```", ""])

    content = "\n".join(lines)
    OUTPUT_PATH.write_text(content, encoding="utf-8-sig")
    OUTPUT_PATH_V2.write_text(content, encoding="utf-8-sig")
    print(OUTPUT_PATH)
    print(OUTPUT_PATH_V2)


if __name__ == "__main__":
    main()
