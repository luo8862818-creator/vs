# Smart Clothing Tag Packet Builder

## One-command Use

Run this Python file:

```powershell
python packet_builder\build_packets.py
```

The script will automatically:

- Generate today's fake sensor records from `00:00:00` to the current time rounded down to 10 minutes.
- Keep seconds in all `start_time` values, using the format `YYYY-MM-DD HH:MM:SS`.
- Overwrite `01_edit_data/editable_sleep_records.csv` so you can see the generated details.
- Overwrite `01_edit_data/editable_sleep_events.csv` with today's battery event.
- Generate hex packets into `03_generated_packets/generated_sleep_packets.txt`.

## Output Files

Editable generated records:

```text
01_edit_data/editable_sleep_records.csv
```

Editable generated event:

```text
01_edit_data/editable_sleep_events.csv
```

Final packet output:

```text
03_generated_packets/generated_sleep_packets.txt
```

CSV packet output:

```text
03_generated_packets/generated_sleep_packets.csv
```

## Record CSV Format

The record CSV always keeps this exact header:

```csv
packet_group,seq,timezone_code,start_time,interval_min,temp_c,humidity_pct,activity,activity_intensity,fatigue,pressure,reserved,motion_code,motion,stage_code,stage,turn_count,body_move_count,body_move_intensity
```

Every time point has all these fields. None are omitted.

Common fields:

- `seq`: packet sequence number. Rows in the same `packet_group` use the same `seq`.
- `start_time`: start time of that packet group, with seconds.
- `interval_min`: interval between records in the same group. It is fixed to `10`.
- `temp_c`: temperature. Every time point has it.
- `humidity_pct`: humidity / sweat-like value. Every time point has it.
- `activity`: activity amount. During sleep it can be `0`; after wake-up it increases.
- `activity_intensity`: activity intensity. It can be `0`; walking/running/fall can be higher.
- `fatigue`: fatigue value. Every time point has it.
- `pressure`: pressure value. Every time point has it.
- `motion_code`: motion status code. Every time point has it.
- `stage_code`: sleep stage code. Every time point has it.
- `turn_count`: turn-over count. It is meaningful during sleep.
- `body_move_count`: body movement count. It is meaningful during sleep.
- `body_move_intensity`: body movement intensity. Every time point has it.

## Motion Codes

- `0`: quiet
- `1`: walking
- `2`: running
- `3`: supine
- `4`: fall
- `5`: unknown
- `6`: suspected_fall
- `7`: inverted
- `8`: prone
- `9`: left_side
- `10`: right_side

## Sleep Stage Codes

- `0`: awake
- `1`: REM
- `2`: light_sleep
- `3`: deep_sleep

## Auto-generation Rules

- Time range: today `00:00:00` to current time rounded down to 10 minutes.
- Interval: one record every 10 minutes.
- Every hour from `00:00` to the current hour has at least one record.
- No future timestamp is generated.
- Every record keeps the full CSV fields. No field is omitted.
- Every `start_time` keeps seconds, using `YYYY-MM-DD HH:MM:SS`.
- Rows in the same `packet_group` keep the same `seq`, `timezone_code`, `start_time`, and `interval_min`.
- Each `packet_group` contains at most 21 records.
- `00:00` to `08:00` is generated as a continuous sleep period.
- Sleep period includes awake, REM, light sleep, and deep sleep changes.
- Sleep period includes posture changes, turn-over count, body movement count, and body movement intensity.
- Sleep period may still include high temperature and high humidity/sweat-like data.
- After `08:00`, records are generated as awake/activity data.
- Activity increases after wake-up.
- At least one generated record has `temp_c > 34`.
- At least one generated record has `humidity_pct > 80`.
- If the generated range reaches after `08:00`, at least one fall record is inserted with `motion_code=4`.
- Packets are split automatically, with at most 21 records per `BB+BD` group.
- A today's battery event is generated automatically.

## Built-in Checks

Before packets are built, `build_packets.py` checks:

- CSV header and all required fields exist.
- Motion code matches motion name.
- Sleep stage code matches sleep stage name.
- Generated time points are continuous 10-minute points from `00:00:00`.
- The last generated data point is not in the future.
- Every hour from `00:00` to the current hour is covered.
- At least one high temperature and high humidity record exists.
- Sleep records include turn count, body movement count, and body movement intensity.
- If enough sleep time exists, light sleep, deep sleep, and REM are present.
- If data reaches after `08:00`, activity grows and one fall record exists.

## Event CSV Format

The event CSV keeps this header:

```csv
packet,seq,timezone_code,time,event_id,extra_hex,payload_hex
```

Default rows:

```csv
BE,0,20,YYYY-MM-DD HH:MM:SS,2,<battery_and_voltage_hex>,
BF,,,,,,01
```

For `BE` event:

- `event_id=2` means battery event.
- `extra_hex` format is `battery voltage ffffff`.
- Example: `500f3cffffff`
  - `50` means battery `0x50 = 80`.
  - `0f3c` means voltage `0x0F3C = 3900`.
  - `ffffff` is padding.
