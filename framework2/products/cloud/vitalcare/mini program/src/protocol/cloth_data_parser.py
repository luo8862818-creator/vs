from __future__ import annotations

from dataclasses import asdict, dataclass


class ClothDataParseError(ValueError):
    pass


@dataclass(frozen=True)
class ClothBroadcastData:
    raw: str
    vendor_id: str
    protocol_id: int
    firmware_version: int
    mac_suffix: str
    timezone_id: int
    time_synced: int
    work_mode: int
    temperature: float
    humidity: int
    battery_percent: int | None
    activity_state: int
    activity_count: int | None
    avg_activity_intensity: int | None
    current_activity_intensity: int | None
    tiredness: int | None
    stress: int | None
    comfort: int

    def to_dict(self) -> dict:
        return asdict(self)


def parse_cloth_broadcast(hex_data: str) -> ClothBroadcastData:
    cleaned = hex_data.replace(" ", "").lower()
    if len(cleaned) not in (36, 38):
        raise ClothDataParseError(
            f"协议号 0x02 数据总长度应为 18 bytes/36 hex，或带 1 byte 保留位的 19 bytes/38 hex，实际为 {len(cleaned)} hex"
        )

    try:
        packet = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise ClothDataParseError(f"data 不是合法十六进制: {hex_data}") from exc

    vendor_id = packet[0:2].decode("ascii", errors="ignore")
    if vendor_id != "VS":
        raise ClothDataParseError(f"厂商 ID 应为 VS，实际为 {vendor_id!r}")

    protocol_id = packet[2]
    if protocol_id != 0x02:
        raise ClothDataParseError(f"当前只支持协议号 0x02，实际为 0x{protocol_id:02x}")

    status = packet[8]
    temp_humidity = int.from_bytes(packet[9:11], byteorder="big")
    activity_battery = packet[11]
    activity_count = int.from_bytes(packet[12:14], byteorder="big")

    temp_base = packet[9]
    is_temp_over_20 = (packet[10] & 0x80) != 0
    temperature = round(temp_base / 10 + 20, 1) if is_temp_over_20 else round(temp_base / 10, 1)

    battery_level = (activity_battery >> 4) & 0x0F

    return ClothBroadcastData(
        raw=cleaned,
        vendor_id=vendor_id,
        protocol_id=protocol_id,
        firmware_version=packet[3],
        mac_suffix=packet[4:8].hex(),
        timezone_id=(status >> 3) & 0x1F,
        time_synced=(status >> 2) & 0x01,
        work_mode=status & 0x03,
        temperature=temperature,
        humidity=temp_humidity & 0x7F,
        battery_percent=battery_level * 10 if 0 <= battery_level <= 10 else None,
        activity_state=activity_battery & 0x0F,
        activity_count=None if activity_count == 0xFFFF else activity_count,
        avg_activity_intensity=_invalid_255(packet[14] & 0x7F, packet[14]),
        current_activity_intensity=_invalid_255(packet[15] & 0x7F, packet[15]),
        tiredness=_invalid_255(packet[16], packet[16]),
        stress=_invalid_255(packet[17], packet[17]),
        comfort=0,
    )


def _invalid_255(value: int, raw_value: int) -> int | None:
    return None if raw_value == 0xFF else value
