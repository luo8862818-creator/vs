from pathlib import Path
import csv
import os
import random
import runpy
import sys
from datetime import datetime, time, timedelta


ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "02_run_generator" / "generate_sleep_packets.py"
RECORDS = ROOT / "01_edit_data" / "editable_sleep_records.csv"
EVENTS = ROOT / "01_edit_data" / "editable_sleep_events.csv"
PREVIEW = ROOT / "01_edit_data" / "generated_records_preview.csv"
OUT_TXT = ROOT / "03_generated_packets" / "generated_sleep_packets.txt"
OUT_CSV = ROOT / "03_generated_packets" / "generated_sleep_packets.csv"
INTERVAL_MIN = 10
MAX_RECORDS_PER_GROUP = 21
TIMEZONE_CODE = 20

RECORD_FIELDS = [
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

EVENT_FIELDS = ["packet", "seq", "timezone_code", "time", "event_id", "extra_hex", "payload_hex"]
PREVIEW_FIELDS = ["record_time", *RECORD_FIELDS]

MOTION_NAME = {
    0: "quiet",
    1: "walking",
    2: "running",
    3: "supine",
    4: "fall",
    5: "unknown",
    6: "suspected_fall",
    7: "inverted",
    8: "prone",
    9: "left_side",
    10: "right_side",
}

STAGE_NAME = {
    0: "awake",
    1: "REM",
    2: "light_sleep",
    3: "deep_sleep",
}


def floor_to_interval(dt, minutes):
    minute = (dt.minute // minutes) * minutes
    return dt.replace(minute=minute, second=0, microsecond=0)


def build_time_points(now):
    start = datetime.combine(now.date(), time(0, 0, 0))
    end = floor_to_interval(now, INTERVAL_MIN)
    if end < start:
        end = start

    points = []
    current = start
    while current <= end:
        points.append(current)
        current += timedelta(minutes=INTERVAL_MIN)
    return points


def ensure_hourly_coverage(points, now):
    covered_hours = {point.hour for point in points}
    required_hours = set(range(0, floor_to_interval(now, INTERVAL_MIN).hour + 1))
    missing = sorted(required_hours - covered_hours)
    if missing:
        hours = ", ".join(f"{hour:02d}:00" for hour in missing)
        raise ValueError(f"hourly coverage check failed, missing hours: {hours}")
    return sorted(covered_hours)


def sleep_stage(minutes_from_midnight):
    # A simple sleep-cycle model: light sleep is most common, deep sleep is
    # stronger early in the night, and REM appears near the end of each cycle.
    if minutes_from_midnight < 20:
        return 0
    if minutes_from_midnight >= 460:
        return 0

    cycle = (minutes_from_midnight - 20) % 100
    absolute_hour = minutes_from_midnight // 60
    if cycle < 35:
        return 2
    if cycle < 65:
        return 3 if absolute_hour < 5 else 2
    if cycle < 85:
        return 2
    return 1


def choose_sleep_motion(index, high_body_move):
    if high_body_move:
        return random.choice([3, 8, 9, 10])
    return random.choices([3, 8, 9, 10], weights=[36, 10, 27, 27], k=1)[0]


def choose_awake_motion(index, is_fall):
    if is_fall:
        return 4
    if index % 18 == 0:
        return 2
    return random.choices([0, 1], weights=[35, 65], k=1)[0]


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_record_values(dt, index, anomaly_index, fall_index, activity, turn_count):
    minutes = dt.hour * 60 + dt.minute
    sleeping = minutes < 8 * 60
    high_temp_humidity = index == anomaly_index
    is_fall = index == fall_index

    if sleeping:
        stage_code = sleep_stage(minutes)
        high_body_move = index % random.randint(5, 9) == 0 or high_temp_humidity
        if index > 0 and high_body_move:
            turn_count += 1
        motion_code = choose_sleep_motion(index, high_body_move)
        activity_intensity = 0
        body_move_count = random.randint(3, 8) if high_body_move else random.randint(0, 2)
        body_move_intensity = random.randint(8, 18) if high_body_move else random.randint(0, 6)
        fatigue = random.randint(1, 4)
        pressure = random.randint(2, 7)
    else:
        stage_code = 0
        motion_code = choose_awake_motion(index, is_fall)
        if activity == 0 and not is_fall:
            motion_code = 1
        if motion_code == 0:
            activity += random.randint(0, 8)
            activity_intensity = random.randint(0, 2)
        elif motion_code == 1:
            activity += random.randint(20, 60)
            activity_intensity = random.randint(2, 6)
        elif motion_code == 2:
            activity += random.randint(60, 120)
            activity_intensity = random.randint(6, 10)
        else:
            activity += random.randint(5, 20)
            activity_intensity = random.randint(0, 3)
        body_move_count = random.randint(7, 14) if is_fall else random.randint(0, 5)
        body_move_intensity = random.randint(18, 35) if is_fall else random.randint(0, 12)
        fatigue = random.randint(2, 8)
        pressure = random.randint(3, 12)
        turn_count = 0

    if high_temp_humidity:
        temp_c = round(random.uniform(34.2, 35.8), 1)
        humidity = random.randint(81, 90)
        body_move_count = max(body_move_count, random.randint(4, 8))
        body_move_intensity = max(body_move_intensity, random.randint(10, 20))
    elif sleeping:
        temp_c = round(random.uniform(28.4, 32.4) + min(minutes / 480, 1.0), 1)
        humidity = random.randint(58, 78)
    else:
        temp_c = round(random.uniform(29.0, 33.4), 1)
        humidity = random.randint(45, 78)

    return {
        "temp_c": f"{temp_c:.1f}",
        "humidity_pct": str(humidity),
        "activity": str(activity),
        "activity_intensity": str(activity_intensity),
        "fatigue": str(fatigue),
        "pressure": str(pressure),
        "reserved": "0",
        "motion_code": str(motion_code),
        "motion": MOTION_NAME[motion_code],
        "stage_code": str(stage_code),
        "stage": STAGE_NAME[stage_code],
        "turn_count": str(turn_count),
        "body_move_count": str(body_move_count),
        "body_move_intensity": str(body_move_intensity),
    }, activity, turn_count


def choose_required_indexes(points):
    anomaly_candidates = [i for i, dt in enumerate(points) if dt >= points[0] + timedelta(hours=1)]
    if not anomaly_candidates:
        anomaly_candidates = list(range(len(points)))
    anomaly_index = random.choice(anomaly_candidates)

    fall_candidates = [i for i, dt in enumerate(points) if dt.hour >= 8]
    fall_index = random.choice(fall_candidates) if fall_candidates else None
    return anomaly_index, fall_index


def generate_records(now):
    points = build_time_points(now)
    covered_hours = ensure_hourly_coverage(points, now)
    anomaly_index, fall_index = choose_required_indexes(points)
    rows = []
    activity = 0
    turn_count = 0

    for index, dt in enumerate(points):
        group_index = index // MAX_RECORDS_PER_GROUP
        group_start = points[group_index * MAX_RECORDS_PER_GROUP]
        values, activity, turn_count = generate_record_values(
            dt,
            index,
            anomaly_index,
            fall_index,
            activity,
            turn_count,
        )
        rows.append(
            {
                "packet_group": str(group_index + 1),
                "seq": str(group_index % 256),
                "timezone_code": str(TIMEZONE_CODE),
                "start_time": group_start.strftime("%Y-%m-%d %H:%M:%S"),
                "interval_min": str(INTERVAL_MIN),
                **values,
            }
        )
    return rows, points[-1], covered_hours


def computed_record_times(rows):
    group_offsets = {}
    times = []
    for row in rows:
        group = row["packet_group"]
        offset = group_offsets.get(group, 0)
        start = datetime.fromisoformat(row["start_time"])
        interval = int(row["interval_min"])
        times.append(start + timedelta(minutes=offset * interval))
        group_offsets[group] = offset + 1
    return times


def validate_generated_records(rows, now, last_time, covered_hours):
    if not rows:
        raise ValueError("no generated records")

    for row_index, row in enumerate(rows, 1):
        missing = [field for field in RECORD_FIELDS if field not in row or str(row[field]).strip() == ""]
        if missing:
            raise ValueError(f"record {row_index} missing fields: {', '.join(missing)}")

        motion_code = int(row["motion_code"])
        stage_code = int(row["stage_code"])
        if row["motion"] != MOTION_NAME[motion_code]:
            raise ValueError(f"record {row_index} motion mismatch")
        if row["stage"] != STAGE_NAME[stage_code]:
            raise ValueError(f"record {row_index} stage mismatch")

    group_rows = {}
    for row in rows:
        group_rows.setdefault(row["packet_group"], []).append(row)
    for group, items in group_rows.items():
        if len(items) > MAX_RECORDS_PER_GROUP:
            raise ValueError(f"packet_group {group} has too many records: {len(items)}")
        first = items[0]
        for item in items:
            for field in ["seq", "timezone_code", "start_time", "interval_min"]:
                if item[field] != first[field]:
                    raise ValueError(f"packet_group {group} has inconsistent {field}")

    times = computed_record_times(rows)
    expected_points = build_time_points(now)
    if times != expected_points:
        raise ValueError("record time series is not continuous 10-minute data from 00:00 to current rounded time")
    if max(times) > floor_to_interval(now, INTERVAL_MIN):
        raise ValueError("future timestamp generated")
    if last_time != times[-1]:
        raise ValueError("last_time does not match last generated record")

    covered = {dt.hour for dt in times}
    if covered != set(covered_hours):
        raise ValueError("hourly coverage summary mismatch")

    high_temp_humidity = any(float(row["temp_c"]) > 34 and int(row["humidity_pct"]) > 80 for row in rows)
    if not high_temp_humidity:
        raise ValueError("missing required high temperature and high humidity record")

    sleep_rows = [(row, dt) for row, dt in zip(rows, times) if dt.hour < 8]
    if sleep_rows:
        for row, _ in sleep_rows:
            for field in ["turn_count", "body_move_count", "body_move_intensity"]:
                int(row[field])

        sleep_stage_codes = {int(row["stage_code"]) for row, _ in sleep_rows}
        sleep_last = sleep_rows[-1][1]
        if sleep_last >= datetime.combine(now.date(), time(0, 20)) and 2 not in sleep_stage_codes:
            raise ValueError("sleep period missing light sleep")
        if sleep_last >= datetime.combine(now.date(), time(1, 0)) and 3 not in sleep_stage_codes:
            raise ValueError("sleep period missing deep sleep")
        if sleep_last >= datetime.combine(now.date(), time(2, 0)) and 1 not in sleep_stage_codes:
            raise ValueError("sleep period missing REM")

    awake_rows = [(row, dt) for row, dt in zip(rows, times) if dt.hour >= 8]
    if awake_rows:
        if not any(int(row["activity"]) > 0 for row, _ in awake_rows):
            raise ValueError("awake period missing activity growth")
        if not any(row["motion_code"] == "4" for row, _ in awake_rows):
            raise ValueError("awake period missing fall record")

    return {
        "high_temp_humidity": high_temp_humidity,
        "sleep_stage_codes": sorted({int(row["stage_code"]) for row, _ in sleep_rows}),
        "has_fall": any(row["motion_code"] == "4" for row in rows),
        "max_activity": max(int(row["activity"]) for row in rows),
    }


def generate_events(last_time):
    battery = random.randint(60, 95)
    voltage = random.randint(3700, 4100)
    extra_hex = f"{battery:02x}{voltage:04x}ffffff"
    rows = [
        {
            "packet": "BE",
            "seq": "0",
            "timezone_code": str(TIMEZONE_CODE),
            "time": last_time.strftime("%Y-%m-%d %H:%M:%S"),
            "event_id": "2",
            "extra_hex": extra_hex,
            "payload_hex": "",
        },
        {
            "packet": "BF",
            "seq": "",
            "timezone_code": "",
            "time": "",
            "event_id": "",
            "extra_hex": "",
            "payload_hex": "01",
        },
    ]
    return rows


def generate_preview_rows(rows):
    times = computed_record_times(rows)
    preview_rows = []
    for row, record_time in zip(rows, times):
        preview_rows.append({"record_time": record_time.strftime("%Y-%m-%d %H:%M:%S"), **row})
    return preview_rows


def generate_editable_csvs():
    now = datetime.now().replace(microsecond=0)
    rows, last_time, covered_hours = generate_records(now)
    checks = validate_generated_records(rows, now, last_time, covered_hours)
    events = generate_events(last_time)
    write_csv(RECORDS, RECORD_FIELDS, rows)
    write_csv(PREVIEW, PREVIEW_FIELDS, generate_preview_rows(rows))
    write_csv(EVENTS, EVENT_FIELDS, events)
    return now, len(rows), last_time, covered_hours, checks


def main():
    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    now, record_count, last_time, covered_hours, checks = generate_editable_csvs()

    script_args = [
        "build",
        "--records",
        str(RECORDS),
        "--events",
        str(EVENTS),
        "--output-txt",
        str(OUT_TXT),
        "--output-csv",
        str(OUT_CSV),
    ]

    print("Generated editable CSV data.", flush=True)
    print(f"Now: {now:%Y-%m-%d %H:%M:%S}", flush=True)
    print(f"Records: {record_count}", flush=True)
    print(f"Last data time: {last_time:%Y-%m-%d %H:%M:%S}", flush=True)
    print(f"Hourly coverage: {covered_hours[0]:02d}:00-{covered_hours[-1]:02d}:00", flush=True)
    print(f"Sleep stages: {checks['sleep_stage_codes']}", flush=True)
    print(f"High temp/humidity: {checks['high_temp_humidity']}", flush=True)
    print(f"Fall record: {checks['has_fall']}", flush=True)
    print(f"Max activity: {checks['max_activity']}", flush=True)
    print(f"Preview records: {PREVIEW}", flush=True)
    print("Building packets...", flush=True)
    print(f"Input records: {RECORDS}", flush=True)
    print(f"Output txt: {OUT_TXT}", flush=True)
    print(flush=True)

    result_code = run_python_script(SCRIPT, cwd=ROOT, args=script_args)
    print()

    if result_code == 0:
        print("Done.")
        print(f"TXT: {OUT_TXT}")
        print(f"CSV: {OUT_CSV}")
    else:
        print("Failed. Please check the CSV data.")

    return result_code


def run_python_script(path, cwd, args=None):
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


if __name__ == "__main__":
    raise SystemExit(main())
