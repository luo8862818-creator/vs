import argparse
import csv
from collections import OrderedDict
from datetime import datetime, timedelta
from pathlib import Path


DEFAULT_RECORDS = "editable_sleep_records.csv"
DEFAULT_EVENTS = "editable_sleep_events.csv"


MOTION = {
    "quiet": 0,
    "walking": 1,
    "running": 2,
    "supine": 3,
    "fall": 4,
    "unknown": 5,
    "suspected_fall": 6,
    "inverted": 7,
    "prone": 8,
    "left_side": 9,
    "right_side": 10,
}

STAGE = {
    "awake": 0,
    "rem": 1,
    "light_sleep": 2,
    "deep_sleep": 3,
}


def parse_int(value, field_name, minimum=0, maximum=None):
    text = str(value).strip()
    if text.lower().startswith("0x"):
        number = int(text, 16)
    else:
        number = int(text)
    if number < minimum or (maximum is not None and number > maximum):
        raise ValueError(f"{field_name}={number} out of range {minimum}..{maximum}")
    return number


def parse_motion(row):
    if row.get("motion_code", "").strip() != "":
        return parse_int(row["motion_code"], "motion_code", 0, 15)
    name = row.get("motion", "").strip().lower()
    if name not in MOTION:
        raise ValueError(f"unknown motion {name!r}")
    return MOTION[name]


def parse_stage(row):
    if row.get("stage_code", "").strip() != "":
        return parse_int(row["stage_code"], "stage_code", 0, 3)
    name = row.get("stage", "").strip().lower()
    if name not in STAGE:
        raise ValueError(f"unknown stage {name!r}")
    return STAGE[name]


def pack_rtc(dt):
    year_offset = dt.year - 2025
    if not 0 <= year_offset <= 31:
        raise ValueError("RTC year must be in 2025..2056")
    value = (
        (1 << 31)
        | (year_offset << 26)
        | (dt.month << 22)
        | (dt.day << 17)
        | (dt.hour << 12)
        | (dt.minute << 6)
        | dt.second
    )
    return value.to_bytes(4, "big")


def pack_record(row):
    temp10 = int(round(float(row["temp_c"]) * 10))
    humidity = parse_int(row["humidity_pct"], "humidity_pct", 0, 127)
    th = (temp10 << 7) | humidity
    activity = parse_int(row["activity"], "activity", 0, 65535)
    intensity = parse_int(row["activity_intensity"], "activity_intensity", 0, 255)
    fatigue = parse_int(row["fatigue"], "fatigue", 0, 255)
    pressure = parse_int(row["pressure"], "pressure", 0, 255)
    reserved = parse_int(row.get("reserved", "0") or "0", "reserved", 0, 3)
    motion = parse_motion(row)
    stage = parse_stage(row)
    sleep_byte = (reserved << 6) | (motion << 2) | stage
    turn = parse_int(row["turn_count"], "turn_count", 0, 255)
    body_count = parse_int(row["body_move_count"], "body_move_count", 0, 255)
    body_intensity = parse_int(row["body_move_intensity"], "body_move_intensity", 0, 255)
    return (
        th.to_bytes(2, "big")
        + activity.to_bytes(2, "big")
        + bytes([intensity, fatigue, pressure, sleep_byte, turn, body_count, body_intensity])
    )


def packet(code, payload):
    if len(payload) > 255:
        raise ValueError(f"payload too long for code 0x{code:02X}: {len(payload)}")
    return bytes([code, len(payload)]) + payload


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def export_template(parsed_records_path, output_path, parsed_summary_path):
    source = read_csv(parsed_records_path)
    intervals = read_intervals(parsed_summary_path)
    rows = []
    for row in source:
        rows.append(
            {
                "packet_group": row["input_frame"],
                "seq": row["bd_seq"],
                "timezone_code": "20",
                "start_time": first_time_for_group(source, row["input_frame"]),
                "interval_min": intervals.get(row["input_frame"], interval_for_group(source, row["input_frame"])),
                "temp_c": row["temp_c"],
                "humidity_pct": row["humidity_pct"],
                "activity": row["activity"],
                "activity_intensity": row["activity_intensity"],
                "fatigue": row["fatigue"],
                "pressure": row["pressure"],
                "reserved": row["reserved"],
                "motion_code": row["motion_code"],
                "motion": row["motion"],
                "stage_code": row["stage_code"],
                "stage": row["stage"],
                "turn_count": row["turn_count"],
                "body_move_count": row["body_move_count"],
                "body_move_intensity": row["body_move_intensity"],
            }
        )
    fieldnames = list(rows[0].keys())
    write_csv(output_path, fieldnames, rows)


def read_intervals(parsed_summary_path):
    path = Path(parsed_summary_path)
    if not path.exists():
        return {}
    intervals = {}
    for row in read_csv(path):
        if row.get("packet") == "BB_start":
            intervals[row["input_frame"]] = row["interval_field"]
    return intervals


def first_time_for_group(rows, group):
    for row in rows:
        if row["input_frame"] == group:
            return row["computed_time_minute_interval"]
    raise ValueError(f"group {group} not found")


def interval_for_group(rows, group):
    times = [
        datetime.fromisoformat(row["computed_time_minute_interval"])
        for row in rows
        if row["input_frame"] == group
    ]
    if len(times) < 2:
        return "0"
    return str(int((times[1] - times[0]).total_seconds() // 60))


def build_history_packets(records_path):
    rows = read_csv(records_path)
    groups = OrderedDict()
    for row in rows:
        groups.setdefault(row["packet_group"], []).append(row)

    packets = []
    latest_start = None
    last_tz = 20
    last_seq = 0
    for group_rows in groups.values():
        first = group_rows[0]
        seq = parse_int(first["seq"], "seq", 0, 255)
        tz = parse_int(first["timezone_code"], "timezone_code", 0, 255)
        start = datetime.fromisoformat(first["start_time"])
        interval = parse_int(first["interval_min"], "interval_min", 0, 255)
        count = len(group_rows)
        bb_payload = bytes([seq, tz]) + pack_rtc(start) + bytes([count, interval])
        bd_payload = bytes([seq]) + b"".join(pack_record(row) for row in group_rows)
        packets.append(packet(0xBB, bb_payload) + packet(0xBD, bd_payload))
        if latest_start is None or start > latest_start:
            latest_start = start
        last_tz = tz
        last_seq = seq

    end_time = (latest_start or datetime.now()).replace(microsecond=0) + timedelta(seconds=1)
    end_payload = bytes([(last_seq + 1) & 0xFF, last_tz]) + pack_rtc(end_time) + b"\x00\x00"
    packets.append(packet(0xBB, end_payload))
    return packets


def build_event_packets(events_path):
    path = Path(events_path)
    if not path.exists():
        return []
    packets = []
    for row in read_csv(path):
        packet_type = row.get("packet", "").strip().upper()
        if packet_type == "BE":
            seq = parse_int(row["seq"], "event seq", 0, 255)
            tz = parse_int(row["timezone_code"], "event timezone_code", 0, 255)
            dt = datetime.fromisoformat(row["time"])
            event_id = parse_int(row["event_id"], "event_id", 0, 255)
            extra = bytes.fromhex(row["extra_hex"].strip())
            packets.append(packet(0xBE, bytes([seq, tz]) + pack_rtc(dt) + bytes([event_id]) + extra))
        elif packet_type == "BF":
            packets.append(packet(0xBF, bytes.fromhex(row["payload_hex"].strip())))
    return packets


def write_outputs(packets, output_txt, output_csv):
    hexes = [p.hex() for p in packets]
    Path(output_txt).write_text(",\n".join(f'"{h}"' for h in hexes) + "\n", encoding="ascii")
    with open(output_csv, "w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=["index", "hex"])
        writer.writeheader()
        for index, hex_value in enumerate(hexes, 1):
            writer.writerow({"index": index, "hex": hex_value})


def export_default_events(output_path):
    rows = [
        {
            "packet": "BE",
            "seq": "0",
            "timezone_code": "20",
            "time": "2026-01-05 00:00:41",
            "event_id": "2",
            "extra_hex": "070b39ffffff",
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
    write_csv(output_path, list(rows[0].keys()), rows)


def main():
    parser = argparse.ArgumentParser(description="Generate VS-SC02 sleep history BLE packets from editable CSV files.")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Create editable CSV files from parsed CSV files.")
    init.add_argument("--parsed-records", default="parsed_sleep_records.csv")
    init.add_argument("--parsed-summary", default="parsed_sleep_summary.csv")
    init.add_argument("--records", default=DEFAULT_RECORDS)
    init.add_argument("--events", default=DEFAULT_EVENTS)

    build = sub.add_parser("build", help="Build hex packets from editable CSV files.")
    build.add_argument("--records", default=DEFAULT_RECORDS)
    build.add_argument("--events", default=DEFAULT_EVENTS)
    build.add_argument("--output-txt", default="generated_sleep_packets.txt")
    build.add_argument("--output-csv", default="generated_sleep_packets.csv")
    build.add_argument("--no-events", action="store_true")

    args = parser.parse_args()
    if args.command == "init":
        export_template(args.parsed_records, args.records, args.parsed_summary)
        export_default_events(args.events)
        print(f"wrote {args.records} and {args.events}")
        return

    packets = build_history_packets(args.records)
    if not args.no_events:
        packets.extend(build_event_packets(args.events))
    write_outputs(packets, args.output_txt, args.output_csv)
    print(f"wrote {len(packets)} packets to {args.output_txt} and {args.output_csv}")


if __name__ == "__main__":
    main()
