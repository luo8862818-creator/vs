from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
FAILED_PATH = ROOT / "reports" / "failed_cases_analysis.yaml"
OUTPUT_PATH = ROOT / "reports" / "latest_failed_cases_readable.md"

URL_MAP = {
    "latest_cloth_data_with_bcg": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/wx/getLatestClothDataWithBcg",
    "history_temp_sweat_chart_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getTempSweatHistoryChartDress",
    "history_exercise_amount": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getExerciseAmount",
    "history_alarm_overview_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/alarmOverviewDress",
    "history_stress_tired_chart_dress": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getStressTiredHistoryChartDress",
    "history_hr_resp": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/history/getHrAndResp",
    "sleep_history": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/sleep/getSleepHistory",
    "sleep_history_by_duration": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/sleep/getSleepHistoryByDuration",
}


def dump_yaml(value: Any, limit: int = 1600) -> str:
    text = yaml.safe_dump(value, allow_unicode=True, sort_keys=False).strip()
    if len(text) > limit:
        return text[:limit] + "\n...（内容过长已截断，完整内容见 reports/failed_cases_analysis.yaml）"
    return text


def title(item: dict[str, Any]) -> str:
    api = item.get("api_name") or "unknown"
    case_name = str(item.get("case_name") or "")
    actual = item.get("actual")
    expected = item.get("expected")

    if isinstance(expected, dict) and expected.get("success") is False:
        if isinstance(actual, dict) and actual.get("success") is True:
            return f"{api} 异常参数未拦截，接口仍返回 success=true"
    if "success" in case_name:
        return f"{api} 正向用例响应结构不符合文档断言"
    return f"{api} 用例未通过：{case_name}"


def main() -> None:
    data = yaml.safe_load(FAILED_PATH.read_text(encoding="utf-8")) or {}
    failed_cases = data.get("failed_cases", [])
    lines = [
        "# 新增接口失败用例分析",
        "",
        f"- 来源：`{FAILED_PATH.relative_to(ROOT)}`",
        f"- 失败数量：{len(failed_cases)}",
        "- 说明：以下内容按本次 pytest 实际响应生成，可直接用于提缺陷；完整响应和输出文件仍保存在 `outputs/` 与 `reports/failed_cases_analysis.yaml`。",
        "",
    ]

    for index, item in enumerate(failed_cases, start=1):
        api = item.get("api_name") or "unknown"
        lines.extend(
            [
                f"## BUG-{index:02d} {title(item)}",
                "",
                f"- 用例：`{item.get('case_name')}`",
                f"- 接口：`{api}`",
                f"- URL：`{URL_MAP.get(api, '未配置 URL')}`",
                f"- 结论：{item.get('conclusion') or '未通过'}",
                "",
                "**请求参数**",
                "```yaml",
                dump_yaml(item.get("request") or {}, 1200),
                "```",
                "",
                "**断言/期望**",
                "```yaml",
                dump_yaml(item.get("expected"), 1000),
                "```",
                "",
                "**接口实际返回**",
                "```yaml",
                dump_yaml(item.get("response"), 1600),
                "```",
                "",
                "**为什么未通过**",
                "",
                f"- {item.get('reason')}",
            ]
        )
        if item.get("actual") is not None:
            lines.extend(
                [
                    "- 断言差异：",
                    "```yaml",
                    dump_yaml({"expected": item.get("expected"), "actual": item.get("actual")}, 1000),
                    "```",
                ]
            )
        details = item.get("details")
        if details:
            lines.extend(["- 详细字段差异：", "```yaml", dump_yaml(details, 1200), "```"])
        lines.extend(["", "**建议缺陷结论**", ""])
        if isinstance(item.get("actual"), dict) and item["actual"].get("success") is True:
            lines.append("- 接口缺少参数/格式校验，异常入参被当作成功处理。")
        elif "数组" in str(item.get("reason")) or "结构" in str(item.get("reason")):
            lines.append("- 接口成功返回但 result 结构、字段名或数据内容与文档断言不一致。")
        else:
            lines.append("- 接口实际响应与需求断言不一致，请按请求参数复现后确认返回逻辑。")
        lines.append("")

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8-sig")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
