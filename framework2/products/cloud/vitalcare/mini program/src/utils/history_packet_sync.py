from __future__ import annotations

import ast
import csv
import os
import runpy
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from src.utils.yaml_io import project_path, read_yaml, write_yaml


ROOT_DIR = project_path(".")
PACKET_BUILDER_DIR = ROOT_DIR / "tools" / "packet_builder"
PACKET_BUILDER_ENTRY = PACKET_BUILDER_DIR / "build_packets.py"
GENERATED_PREVIEW_CSV = PACKET_BUILDER_DIR / "01_edit_data" / "generated_records_preview.csv"
GENERATED_PACKETS_TXT = PACKET_BUILDER_DIR / "03_generated_packets" / "generated_sleep_packets.txt"

EXPECTED_CSV = ROOT_DIR / "data" / "expected" / "history_cloth_flow.csv"
EXPECTED_YAML = ROOT_DIR / "data" / "expected" / "history_cloth_flow.yaml"
PARSE_HISTORY_CASE = ROOT_DIR / "data" / "cases" / "parse_history_data" / "test_parse_history_data.yaml"

DATE_SYNC_FILES = [
    ROOT_DIR / "data" / "cases" / "history_flow" / "test_parse_history_then_query.yaml",
    ROOT_DIR / "data" / "cases" / "history_temp_sweat_chart_dress" / "test_history_temp_sweat_chart_dress.yaml",
    ROOT_DIR / "data" / "cases" / "history_exercise_amount" / "test_history_exercise_amount.yaml",
    ROOT_DIR / "data" / "cases" / "history_alarm_overview_dress" / "test_history_alarm_overview_dress.yaml",
    ROOT_DIR / "data" / "cases" / "history_stress_tired_chart_dress" / "test_history_stress_tired_chart_dress.yaml",
    ROOT_DIR / "data" / "cases" / "history_hr_resp" / "test_history_hr_resp.yaml",
    ROOT_DIR / "data" / "cases" / "sleep_history" / "test_sleep_history.yaml",
    ROOT_DIR / "data" / "cases" / "sleep_history_by_duration" / "test_sleep_history_by_duration.yaml",
]

BASELINE_FIELDS = [
    "packet_group",
    "seq",
    "timezone_code",
    "start_time",
    "interval_min",
    "temp_c",
    "humidity_pct",
    "activity",
    "activity_intensity",
    "fatigue",
    "pressure",
    "reserved",
    "motion_code",
    "motion",
    "stage_code",
    "stage",
    "turn_count",
    "body_move_count",
    "body_move_intensity",
]

STAGE_NAMES = {
    "awake": "清醒",
    "REM": "REM快速眼动期",
    "light_sleep": "浅睡",
    "deep_sleep": "深睡",
}


def sync_history_packet_data(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or read_yaml("data/config.yaml")
    builder_config = config.get("history_packet_builder", {}) or {}
    if builder_config.get("enabled") is False:
        return {"enabled": False, "skipped": True}

    if not PACKET_BUILDER_ENTRY.exists():
        raise FileNotFoundError(f"历史数据构造器不存在：{PACKET_BUILDER_ENTRY}")

    total = int(builder_config.get("total", 336))
    mac = str(builder_config.get("mac", "4852000000ab"))
    duration = int(builder_config.get("duration", 24))
    zone_id = int(builder_config.get("zoneId", 8))

    result_code = _run_python_script(PACKET_BUILDER_ENTRY, cwd=PACKET_BUILDER_DIR)
    if result_code != 0:
        raise RuntimeError(f"历史数据构造失败，返回码：{result_code}")

    rows = _read_generated_rows(GENERATED_PREVIEW_CSV)
    if not rows:
        raise RuntimeError(f"历史数据构造结果为空：{GENERATED_PREVIEW_CSV}")

    packets = _read_generated_packets(GENERATED_PACKETS_TXT)
    generated_date = _generated_date(rows)

    _write_expected_csv(rows)
    expected_data = _build_expected_yaml(
        rows=rows,
        packets=packets,
        generated_date=generated_date,
        total=total,
        mac=mac,
        duration=duration,
        zone_id=zone_id,
    )
    write_yaml(EXPECTED_YAML, expected_data)
    _sync_parse_history_success_case(packets=packets, total=total, mac=mac, duration=duration)

    updated_date_files = []
    for path in DATE_SYNC_FILES:
        if path.exists() and _sync_success_case_dates(path, generated_date):
            updated_date_files.append(_relative(path))

    summary = {
        "enabled": True,
        "generated_date": generated_date,
        "total": total,
        "mac": mac,
        "duration": duration,
        "zoneId": zone_id,
        "record_count": len(rows),
        "packet_count": len(packets),
        "source": {
            "records_csv": _relative(GENERATED_PREVIEW_CSV),
            "packets_txt": _relative(GENERATED_PACKETS_TXT),
        },
        "synced_to": [
            _relative(EXPECTED_CSV),
            _relative(EXPECTED_YAML),
            _relative(PARSE_HISTORY_CASE),
        ],
        "updated_date_files": updated_date_files,
    }
    write_yaml(ROOT_DIR / "outputs" / "history_packet_sync_summary.yaml", summary)
    write_yaml(ROOT_DIR / "reports" / "history_packet_sync_summary.yaml", summary)
    return summary


def _run_python_script(path: Path, cwd: Path, args: list[str] | None = None) -> int:
    """Run a Python script in-process so packaged exe does not relaunch itself."""
    args = args or []
    old_cwd = Path.cwd()
    old_argv = sys.argv[:]
    os.chdir(cwd)
    sys.argv = [str(path), *args]
    try:
        try:
            runpy.run_path(str(path), run_name="__main__")
            return 0
        except SystemExit as exc:
            code = exc.code
            if code is None:
                return 0
            if isinstance(code, int):
                return code
            return 1
    finally:
        sys.argv = old_argv
        os.chdir(old_cwd)


def _read_generated_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def _read_generated_packets(path: Path) -> list[str]:
    text = path.read_text(encoding="ascii").strip()
    if not text:
        return []
    packets = ast.literal_eval(f"[{text}]")
    if not isinstance(packets, list) or not all(isinstance(item, str) for item in packets):
        raise ValueError(f"报文文件格式不正确：{path}")
    return packets


def _generated_date(rows: list[dict[str, str]]) -> str:
    first = rows[0].get("record_time") or rows[0].get("start_time")
    return datetime.strptime(str(first), "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d")


def _write_expected_csv(rows: list[dict[str, str]]) -> None:
    EXPECTED_CSV.parent.mkdir(parents=True, exist_ok=True)
    with EXPECTED_CSV.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=BASELINE_FIELDS, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in BASELINE_FIELDS})


def _build_expected_yaml(
    rows: list[dict[str, str]],
    packets: list[str],
    generated_date: str,
    total: int,
    mac: str,
    duration: int,
    zone_id: int,
) -> dict[str, Any]:
    return {
        "metadata": {
            "date": generated_date,
            "mac": mac,
            "userId": "$self_user_id",
            "zoneId": zone_id,
            "total": total,
            "duration": duration,
        },
        "parse_request": {
            "total": total,
            "mac": mac,
            "userId": "$self_user_id",
            "duration": duration,
            "broadcastBluetoothData": packets,
        },
        "sleep": _build_sleep_expectation(rows),
        "points": _build_hourly_points(rows),
    }


def _build_sleep_expectation(rows: list[dict[str, str]]) -> dict[str, Any]:
    sorted_rows = sorted(rows, key=_row_time)
    awake_count = 0
    previous_awake = False
    max_turns = 0
    body_move = 0

    for row in sorted_rows:
        stage = str(row.get("stage", ""))
        is_awake = stage == "awake" or str(row.get("stage_code", "")) == "0"
        if is_awake and not previous_awake:
            awake_count += 1
        previous_awake = is_awake
        max_turns = max(max_turns, _to_int(row.get("turn_count")))
        body_move += _to_int(row.get("body_move_count"))

    return {
        "turns": max_turns,
        "bodyMove": body_move,
        "awake": awake_count,
        "stageCsvPath": "data/expected/history_cloth_flow.csv",
        "stageIntervals": [],
    }


def _build_hourly_points(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[_row_time(row).strftime("%H:00")].append(row)

    points = []
    for hour in range(24):
        key = f"{hour:02d}:00"
        items = grouped.get(key, [])
        points.append(
            {
                "time": key,
                "temp": _max_float(items, "temp_c"),
                "sweat": _max_float(items, "humidity_pct"),
                "step": _max_int(items, "activity"),
                "tiredness": _max_float(items, "fatigue"),
                "stress": _max_float(items, "pressure"),
                "tempAlarm": 1
                if any(_to_float(row.get("temp_c")) < 26 or _to_float(row.get("temp_c")) > 34 for row in items)
                else 0,
                "sweatAlarm": 1
                if any(
                    _to_float(row.get("humidity_pct")) < 20 or _to_float(row.get("humidity_pct")) > 80
                    for row in items
                )
                else 0,
                "falldown": 1 if any(_to_int(row.get("motion_code")) in {4, 6} for row in items) else 0,
            }
        )
    return points


def _sync_parse_history_success_case(packets: list[str], total: int, mac: str, duration: int) -> None:
    docs = _read_yaml_documents(PARSE_HISTORY_CASE)
    for doc in docs:
        if not isinstance(doc, dict) or doc.get("name") != "parse_history_data_success":
            continue
        body = doc["steps"][0]["request"]["body"]
        body["total"] = total
        body["mac"] = mac
        body["duration"] = duration
        body["broadcastBluetoothData"] = packets
        break
    _write_yaml_documents(PARSE_HISTORY_CASE, docs)


def _sync_success_case_dates(path: Path, generated_date: str) -> bool:
    docs = _read_yaml_documents(path)
    changed = False
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        name = str(doc.get("name", ""))
        is_history_flow = path.resolve() == DATE_SYNC_FILES[0].resolve()
        if not is_history_flow:
            if "_success" not in name:
                continue
            if any(text in name for text in ("missing", "invalid", "empty", "wrong", "no_token", "expired")):
                continue
        if _replace_date_fields(doc, generated_date):
            changed = True
    if changed:
        _write_yaml_documents(path, docs)
    return changed


def _replace_date_fields(value: Any, generated_date: str) -> bool:
    changed = False
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"dayStart", "dayEnd", "dateStart", "dateEnd", "date"} and isinstance(child, str):
                if child != generated_date:
                    value[key] = generated_date
                    changed = True
            elif _replace_date_fields(child, generated_date):
                changed = True
    elif isinstance(value, list):
        for child in value:
            if _replace_date_fields(child, generated_date):
                changed = True
    return changed


def _read_yaml_documents(path: Path) -> list[Any]:
    with path.open("r", encoding="utf-8") as file:
        return list(yaml.safe_load_all(file))


def _write_yaml_documents(path: Path, docs: list[Any]) -> None:
    with path.open("w", encoding="utf-8") as file:
        yaml.safe_dump_all(docs, file, allow_unicode=True, sort_keys=False, explicit_start=False)


def _row_time(row: dict[str, str]) -> datetime:
    if row.get("record_time"):
        return datetime.strptime(str(row["record_time"]), "%Y-%m-%d %H:%M:%S")

    group_index = int(row.setdefault("_group_index", "0"))
    start = datetime.strptime(str(row["start_time"]), "%Y-%m-%d %H:%M:%S")
    interval = int(float(row.get("interval_min") or 0))
    return start + timedelta(minutes=group_index * interval)


def _max_float(rows: list[dict[str, str]], field: str) -> float | int:
    if not rows:
        return 0
    return max(_to_float(row.get(field)) for row in rows)


def _max_int(rows: list[dict[str, str]], field: str) -> int:
    if not rows:
        return 0
    return max(_to_int(row.get(field)) for row in rows)


def _to_float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _to_int(value: Any) -> int:
    if value in (None, ""):
        return 0
    return int(float(value))


def _relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()


__all__ = ["sync_history_packet_data"]
