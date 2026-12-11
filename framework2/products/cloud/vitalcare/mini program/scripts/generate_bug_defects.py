from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
FAILED_PATH = ROOT / "reports" / "failed_cases_analysis.yaml"
OUTPUT_PATH = ROOT / "reports" / "bug_defects.md"

URL_MAP = {
    "latest_cloth_data": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/wx/getLatestClothData",
    "save_user_info": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/user/sysUserDevice/saveUserInfo",
    "family_list_wx": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/family/listWx",
    "family_user_qrcode": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/family/getUserQRCode",
    "family_user_info": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/family/getUserInfo",
    "family_unfollow": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/family/unfollow",
    "family_invite_pending": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/family/invite/pending",
    "music_get_list": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/music/getList",
    "music_add_loved": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/music/addLoved",
    "music_cancel_loved": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/sys/music/cancelLoved",
    "customer_send_suggestion": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/customer/sendSuggestion",
    "setting_update_sensitivity": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/setting/sbSetting/updateSensitivity",
    "setting_get_sensitivity": "https://wxtest-smartclothes.vitalsilicon.com/api/sleeping-bag/setting/sbSetting/getSensitivity",
}


def dump_yaml(value: Any, max_len: int = 1800) -> str:
    text = yaml.safe_dump(value, allow_unicode=True, sort_keys=False).strip()
    if len(text) > max_len:
        return text[:max_len] + "\n...（内容过长已截断，完整数据见 reports/failed_cases_analysis.yaml）"
    return text


def bug_title(item: dict[str, Any]) -> str:
    api = item.get("api_name")
    case = str(item.get("case_name", ""))
    expected = item.get("expected")
    actual = item.get("actual")

    if api == "latest_cloth_data":
        return "首页服装数据与 MQTT 上报解析值不一致"
    if api == "save_user_info":
        return "保存个人信息接口未拦截非法身高、体重、性别参数"
    if api == "family_user_qrcode" and "success" in case:
        return "获取个人二维码接口返回 jpg 路径，与预期 png 不一致"
    if api == "family_user_qrcode" and "missing_size" in case:
        return "获取个人二维码接口缺少 height/width 仍返回成功"
    if api == "setting_get_sensitivity" and case == "setting_get_sensitivity_success":
        return "查询灵敏度成功响应 message 与文档不一致"
    if isinstance(actual, dict) and actual.get("success") is True:
        if isinstance(expected, dict) and expected.get("success") is False:
            return f"{api} 异常参数未拦截仍返回成功"
    if isinstance(actual, dict) and "message" in actual:
        return f"{api} 返回 message 与期望不一致"
    return f"{api} 用例未通过"


def bug_suggestion(item: dict[str, Any]) -> str:
    api = item.get("api_name")
    case = str(item.get("case_name", ""))
    expected = item.get("expected")
    actual = item.get("actual")

    if api == "latest_cloth_data":
        return "MQTT 上报后查询首页最新服装数据，接口返回字段与 MQTT 解析值超过允许误差，请确认服务端是否正确消费、落库并查询最新数据。"
    if api == "family_user_qrcode" and "codePath" in str(actual):
        return "二维码接口返回图片路径格式与预期不一致，请确认接口文档要求 png 还是 jpg；如果要求 png，则接口返回错误。"
    if api == "setting_get_sensitivity" and case == "setting_get_sensitivity_success":
        return "查询成功时 message 返回空字符串，与接口文档要求“查询成功”不一致。"
    if isinstance(actual, dict) and actual.get("success") is True:
        if isinstance(expected, dict) and expected.get("success") is False:
            return "异常参数请求未被接口校验拦截，接口返回成功，存在参数校验缺失问题。"
    return "接口实际返回与需求断言不一致，请按请求参数复现并修复返回值或参数校验逻辑。"


def main() -> None:
    data = yaml.safe_load(FAILED_PATH.read_text(encoding="utf-8")) or {}
    failed_cases = data.get("failed_cases", [])

    lines: list[str] = [
        "# 接口自动化失败用例缺陷整理",
        "",
        "来源：`reports/failed_cases_analysis.yaml`",
        f"失败用例数量：{len(failed_cases)}",
        "",
    ]

    for index, item in enumerate(failed_cases, start=1):
        api = item.get("api_name", "unknown")
        case_name = item.get("case_name", "")
        response = item.get("response") or {}
        expected = item.get("expected")
        actual = item.get("actual")
        details = item.get("details")

        lines.extend(
            [
                f"## BUG-{index:02d} {bug_title(item)}",
                "",
                f"- 用例：`{case_name}`",
                f"- 接口：`{api}`",
                f"- URL：`{URL_MAP.get(api, '未配置 URL，请按接口文档补充')}`",
                f"- 结论：{item.get('conclusion') or '未通过'}",
                "",
                "**请求参数**",
                "```yaml",
                dump_yaml(item.get("request") or {}, 1600),
                "```",
                "",
                "**期望结果 / 断言**",
                "```yaml",
                dump_yaml(expected, 1000),
                "```",
                "",
                "**实际返回**",
                "```yaml",
                dump_yaml(response, 1800),
                "```",
                "",
                "**未通过原因**",
                "",
                f"- {item.get('reason')}",
            ]
        )

        if actual is not None:
            lines.extend(
                [
                    "- 断言差异：",
                    "```yaml",
                    dump_yaml({"expected": expected, "actual": actual}, 1000),
                    "```",
                ]
            )

        if api == "latest_cloth_data" and isinstance(details, dict):
            lines.extend(
                [
                    "- 字段差异：",
                    "```yaml",
                    dump_yaml(details.get("failed_assertions"), 1200),
                    "```",
                ]
            )

        lines.extend(["", "**建议缺陷描述**", "", f"- {bug_suggestion(item)}", ""])

    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8-sig")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
