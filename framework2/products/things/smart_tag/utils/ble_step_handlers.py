#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BLE step handlers for pytest-yaml-sanmu
提供 ble::connect, ble::write, ble::disconnect, ble::scan, ble::notify, ble::mac_test, ble::time_sync, ble::mode_switch, ble::read_history 九个step类型
"""

import asyncio
import logging
import statistics
from datetime import datetime, timedelta
from bleak import BleakClient, BleakScanner

logger = logging.getLogger(__name__)

# 全局配置
CONNECTION_TIMEOUT = 15.0
COMMAND_TIMEOUT = 8.0
MAX_RETRIES = 5
RETRY_DELAY = 3.0

# 全局状态：保存当前连接的client和配置
_ble_state = {
    "client": None,
    "device_config": None,
    "notification_queue": [],
    "notification_event": None,
    "notify_started": False
}


async def ble_connect(**kwargs):
    saved_mac = (_ble_state.get("device_config") or {}).get("mac")
    param_mac = kwargs.get("mac")

    if saved_mac and saved_mac != param_mac:
        mac = saved_mac
        logger.info(f"使用更新后的MAC地址: {mac} (原参数: {param_mac})")
    else:
        mac = param_mac or saved_mac

    service_uuid = kwargs.get("service_uuid")
    write_uuid = kwargs.get("write_uuid")
    notify_uuid = kwargs.get("notify_uuid")
    timeout = kwargs.get("timeout", CONNECTION_TIMEOUT)
    max_retries = kwargs.get("max_retries", MAX_RETRIES)

    if not mac:
        raise ValueError("ble::connect 缺少必填参数: mac")

    _ble_state["device_config"] = {
        "mac": mac,
        "service_uuid": service_uuid,
        "write_uuid": write_uuid,
        "notify_uuid": notify_uuid
    }
    _ble_state["notification_queue"] = []
    _ble_state["notification_event"] = asyncio.Event()
    _ble_state["notify_started"] = False

    for attempt in range(1, max_retries + 1):
        try:
            client = BleakClient(mac, timeout=timeout)
            await client.connect()

            if service_uuid:
                svc = client.services.get_service(service_uuid)
                if not svc:
                    raise ValueError(f"服务不存在: {service_uuid}")

            if write_uuid and service_uuid:
                svc = client.services.get_service(service_uuid)
                char = svc.get_characteristic(write_uuid)
                if not char:
                    raise ValueError(f"写入特征不存在: {write_uuid}")

            logger.info(f"BLE连接成功: {mac} (尝试 {attempt}/{max_retries})")
            _ble_state["client"] = client

            if notify_uuid:
                queue = _ble_state["notification_queue"]
                event = _ble_state["notification_event"]

                def cache_handler(sender, data):
                    hex_data = data.hex()
                    queue.append(hex_data)
                    logger.info(f"收到通知(缓存): {hex_data}")
                    event.set()
                    event.clear()

                try:
                    await client.start_notify(notify_uuid, cache_handler)
                    _ble_state["notify_started"] = True
                    logger.info(f"已启用通知: {notify_uuid}")
                except Exception as e:
                    logger.warning(f"启用通知失败: {e}")

            return {"status": "connected", "mac": mac, "attempt": attempt}

        except Exception as e:
            if attempt == max_retries:
                _ble_state["client"] = None
                _ble_state["notify_started"] = False
                raise ConnectionError(f"BLE连接失败(已重试{max_retries}次): {str(e)}")
            logger.warning(f"连接失败: {str(e)}，{RETRY_DELAY}秒后重试...")
            await asyncio.sleep(RETRY_DELAY)


async def ble_write(**kwargs):
    data = kwargs.get("data")
    uuid = kwargs.get("uuid", _ble_state.get("device_config", {}).get("write_uuid"))
    response = kwargs.get("response", True)
    timeout = kwargs.get("timeout", COMMAND_TIMEOUT)

    if not data:
        raise ValueError("ble::write 缺少必填参数: data")
    if not uuid:
        raise ValueError("ble::write 缺少 uuid 参数，且未通过 ble::connect 提供")

    client = _ble_state.get("client")
    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    try:
        await asyncio.wait_for(
            client.write_gatt_char(uuid, bytes.fromhex(str(data)), response=response),
            timeout=timeout
        )
        logger.info(f"BLE写入成功: {data}")
        return {"status": "written", "data": data, "uuid": uuid}
    except asyncio.TimeoutError:
        raise TimeoutError(f"BLE写入超时: {data}")
    except Exception as e:
        raise RuntimeError(f"BLE写入失败: {str(e)}")


async def ble_notify(**kwargs):
    uuid = kwargs.get("uuid", _ble_state.get("device_config", {}).get("notify_uuid"))
    timeout = kwargs.get("timeout", 3.0)

    if not uuid:
        raise ValueError("ble::notify 缺少 uuid 参数，且未通过 ble::connect 提供")

    client = _ble_state.get("client")
    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    queue = _ble_state.get("notification_queue", [])
    event = _ble_state.get("notification_event")

    if _ble_state.get("notify_started") and event is not None:
        if queue:
            queue.clear()
            event.clear()

        logger.info(f"等待通知 (timeout={timeout}秒)...")
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
            if queue:
                last_response = queue[-1]
                queue.clear()
                logger.info(f"收到通知: {last_response}")
                return {"response": last_response, "status": "received"}
        except asyncio.TimeoutError:
            logger.warning(f"通知超时 ({timeout}秒)")
            return {"response": None, "status": "timeout"}

    notification_event = asyncio.Event()
    last_response = None

    def handler(sender, data):
        nonlocal last_response
        last_response = data.hex()
        logger.info(f"收到通知: {last_response}")
        notification_event.set()

    await client.start_notify(uuid, handler)
    try:
        await asyncio.wait_for(notification_event.wait(), timeout=timeout)
        logger.info(f"收到通知: {last_response}")
        return {"response": last_response, "status": "received"}
    except asyncio.TimeoutError:
        logger.warning(f"通知超时 ({timeout}秒)")
        return {"response": None, "status": "timeout"}
    finally:
        try:
            await client.stop_notify(uuid)
        except Exception:
            pass


async def ble_disconnect(**kwargs):
    client = _ble_state.get("client")

    if _ble_state.get("notify_started") and client:
        notify_uuid = (_ble_state.get("device_config") or {}).get("notify_uuid")
        if notify_uuid:
            try:
                await client.stop_notify(notify_uuid)
            except Exception:
                pass

    _ble_state["notify_started"] = False
    _ble_state["notification_queue"] = []
    _ble_state["notification_event"] = None

    if client and client.is_connected:
        mac = client.address
        await client.disconnect()
        logger.info(f"BLE断开连接: {mac}")
        _ble_state["client"] = None
        return {"status": "disconnected", "mac": mac}
    else:
        logger.info("BLE未连接，无需断开")
        _ble_state["client"] = None
        return {"status": "already_disconnected"}


def _parse_manufacturer_data(data_bytes):
    if len(data_bytes) < 16:
        return None

    protocol_version = data_bytes[0]
    firmware_version = data_bytes[1]
    mac_suffix = ':'.join(f'{b:02X}' for b in data_bytes[2:6])

    status_byte = data_bytes[6]
    timezone = (status_byte >> 3) & 0x1F
    time_sync_flag = (status_byte >> 2) & 0x01
    work_mode = status_byte & 0x03
    mode_names = {0: "无效值", 1: "仓储模式", 2: "性能模式", 3: "省电模式"}

    temp_humidity_value = int.from_bytes(data_bytes[7:9], byteorder='big', signed=False)
    bit7 = (temp_humidity_value >> 7) & 0x01
    temperature_X = (temp_humidity_value >> 8) & 0xFF
    if bit7 == 1:
        temperature = temperature_X / 10.0 + 20.0
    else:
        temperature = temperature_X / 10.0
    humidity = temp_humidity_value & 0x7F

    battery_activity_byte = data_bytes[9]
    battery_level = ((battery_activity_byte >> 4) & 0x0F) * 10
    activity_state = battery_activity_byte & 0x0F
    activity_names = {0: "安静", 1: "走路", 2: "跑步", 3: "平躺", 4: "跌倒", 5: "未知", 6: "疑似跌倒", 7: "倒立", 8: "趴着", 9: "左侧身", 10: "右侧身"}

    activity_value = int.from_bytes(data_bytes[10:12], byteorder='big', signed=False)
    avg_intensity = data_bytes[12]
    current_intensity = data_bytes[13]
    fatigue = data_bytes[14]
    stress = data_bytes[15]

    return {
        "protocol_version": protocol_version,
        "firmware_version": firmware_version,
        "mac_suffix": mac_suffix,
        "timezone": timezone,
        "time_synced": time_sync_flag == 1,
        "work_mode": work_mode,
        "work_mode_desc": mode_names.get(work_mode, "未知模式"),
        "temperature": round(temperature, 1),
        "humidity": humidity,
        "battery_level": battery_level,
        "activity_state": activity_state,
        "activity_state_desc": activity_names.get(activity_state, f"未知({activity_state})"),
        "activity_value": activity_value,
        "avg_activity_intensity": avg_intensity,
        "current_activity_intensity": current_intensity,
        "fatigue_index": fatigue,
        "stress_index": stress,
        "raw_data": data_bytes[:16].hex().upper()
    }


async def ble_scan(**kwargs):
    mac = kwargs.get("mac") or (_ble_state.get("device_config") or {}).get("mac")
    duration = kwargs.get("duration", 30)
    collect = kwargs.get("collect", "rssi")

    if not mac:
        raise ValueError("ble::scan 缺少必填参数: mac")

    readings = []

    def callback(device, advertisement_data):
        if device.address.lower() == mac.lower():
            timestamp = datetime.now()
            if collect == "rssi":
                readings.append({
                    "rssi": advertisement_data.rssi,
                    "timestamp": timestamp.isoformat()
                })
            elif collect == "intervals":
                readings.append({
                    "timestamp": timestamp,
                    "rssi": advertisement_data.rssi
                })
            elif collect in ("periods", "manufacturer"):
                entry = {
                    "rssi": advertisement_data.rssi,
                    "timestamp": timestamp
                }
                if collect == "manufacturer":
                    mfr_data = None
                    if hasattr(advertisement_data, 'manufacturer_data'):
                        mfr_data = advertisement_data.manufacturer_data
                    if mfr_data and 0x5356 in mfr_data:
                        parsed = _parse_manufacturer_data(mfr_data[0x5356])
                        if parsed:
                            entry.update(parsed)
                            logger.info(
                                f"广播 #{len(readings)+1} | "
                                f"RSSI={advertisement_data.rssi}dBm | "
                                f"模式={parsed['work_mode_desc']} | "
                                f"温度={parsed['temperature']}°C | "
                                f"湿度={parsed['humidity']}% | "
                                f"电量={parsed['battery_level']}% | "
                                f"活动={parsed['activity_state_desc']} | "
                                f"活动量={parsed['activity_value']} | "
                                f"疲劳={parsed['fatigue_index']} | "
                                f"压力={parsed['stress_index']}"
                            )
                readings.append(entry)

    scanner = BleakScanner(callback)
    await scanner.start()

    try:
        start_time = datetime.now()
        last_log = start_time

        while (datetime.now() - start_time) < timedelta(seconds=duration):
            await asyncio.sleep(0.5)

            if (datetime.now() - last_log) >= timedelta(seconds=5):
                elapsed = (datetime.now() - start_time).total_seconds()
                logger.info(f"扫描进度: {elapsed:.1f}/{duration}秒 | 样本数: {len(readings)}")
                last_log = datetime.now()

    finally:
        await scanner.stop()

    if not readings:
        raise ValueError(f"未检测到设备 {mac} 的任何广播数据")

    if collect == "rssi":
        rssi_values = [r["rssi"] for r in readings]
        result = {
            "mac": mac,
            "samples": len(readings),
            "avg_rssi": round(statistics.mean(rssi_values), 1),
            "min_rssi": min(rssi_values),
            "max_rssi": max(rssi_values),
            "raw_data": readings
        }

    elif collect == "intervals":
        sorted_readings = sorted(readings, key=lambda x: x["timestamp"])
        intervals = []
        for i in range(1, len(sorted_readings)):
            delta = (sorted_readings[i]["timestamp"] - sorted_readings[i-1]["timestamp"]).total_seconds()
            intervals.append(delta)

        if intervals:
            avg_interval = round(statistics.mean(intervals), 3)
            result = {
                "mac": mac,
                "samples": len(readings),
                "avg_interval": avg_interval,
                "min_interval": round(min(intervals), 3),
                "max_interval": round(max(intervals), 3),
                "intervals": intervals
            }

            expected_interval = kwargs.get("expected_interval")
            allowed_multipliers = kwargs.get("allowed_multipliers", [1])
            allowed_error = float(kwargs.get("allowed_error", 0.15))

            if expected_interval is not None:
                expected_interval = float(expected_interval)
                validated = False
                matched_value = None
                for multiplier in allowed_multipliers:
                    expected_val = expected_interval * multiplier
                    if abs(avg_interval - expected_val) <= expected_val * allowed_error:
                        validated = True
                        matched_value = expected_val
                        break

                result["validated"] = validated
                result["matched_value"] = matched_value
                result["expected_interval"] = expected_interval

                if validated:
                    logger.info(f"间隔验证通过: 实际={avg_interval}s, 匹配={matched_value}s")
                else:
                    logger.warning(f"间隔验证失败: 实际={avg_interval}s, 预期={expected_interval}s")
        else:
            result = {
                "mac": mac,
                "samples": len(readings),
                "avg_interval": None,
                "error": "样本不足，无法计算间隔"
            }

    elif collect == "periods":
        sorted_readings = sorted(readings, key=lambda x: x["timestamp"])
        active_duration = float(kwargs.get("active_duration", 10))
        timestamps = [r["timestamp"].timestamp() for r in sorted_readings]

        periods = []
        active_phases = []

        for i in range(1, len(timestamps)):
            delta = timestamps[i] - timestamps[i-1]
            if delta > active_duration * 0.8:
                periods.append(delta)
            else:
                active_phases.append(delta)

        if not periods:
            raise ValueError("未检测到完整的广播周期")

        avg_period = round(statistics.mean(periods), 1)
        result = {
            "mac": mac,
            "samples": len(readings),
            "avg_period": avg_period,
            "min_period": round(min(periods), 1),
            "max_period": round(max(periods), 1),
            "active_duration": round(statistics.mean(active_phases), 1) if active_phases else 0,
            "period_count": len(periods)
        }

        expected_period = kwargs.get("expected_period")
        allowed_error = float(kwargs.get("allowed_error", 0.2))

        if expected_period is not None:
            expected_period = float(expected_period)
            validated = abs(avg_period - expected_period) <= expected_period * allowed_error
            result["validated"] = validated
            result["expected_period"] = expected_period
            result["error_percent"] = round(abs(avg_period - expected_period) / expected_period * 100, 1)

            if validated:
                logger.info(f"周期验证通过: 实际={avg_period}s, 预期={expected_period}s")
            else:
                logger.warning(f"周期验证失败: 实际={avg_period}s, 预期={expected_period}s, 误差={result['error_percent']}%")
        else:
            result["validated"] = None
            result["expected_period"] = None
            result["error_percent"] = None

    elif collect == "manufacturer":
        parsed_readings = [r for r in readings if "work_mode_desc" in r]
        if parsed_readings:
            latest = parsed_readings[-1]
            result = {
                "mac": mac,
                "samples": len(readings),
                "parsed_count": len(parsed_readings),
                **latest
            }
            logger.info(
                f"汇总: 共{len(readings)}次广播, {len(parsed_readings)}次解析成功 | "
                f"最终模式={latest.get('work_mode_desc')}, "
                f"温度={latest.get('temperature')}°C, "
                f"湿度={latest.get('humidity')}%, "
                f"电量={latest.get('battery_level')}%"
            )
        else:
            result = {
                "mac": mac,
                "samples": len(readings),
                "parsed_count": 0,
                "work_mode_desc": "无效值",
                "error": "未解析到有效的厂商数据"
            }

    logger.info(f"扫描完成: {mac}, 样本数: {len(readings)}")
    return result


async def ble_mac_test(**kwargs):
    command = kwargs.get("command")
    target_mac = kwargs.get("target_mac")
    expected_response = kwargs.get("expected_response")
    reset_command = kwargs.get("reset_command")
    should_change = kwargs.get("should_change", False)
    scan_duration = kwargs.get("scan_duration", 10)

    if isinstance(should_change, str):
        should_change = should_change.lower() == "true"

    if not command or not target_mac:
        raise ValueError("ble::mac_test 缺少必填参数: command, target_mac")

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    write_uuid = device_config.get("write_uuid")
    notify_uuid = device_config.get("notify_uuid")
    original_mac = device_config.get("mac")

    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    notification_event = asyncio.Event()
    last_response = None

    def notify_handler(sender, data):
        nonlocal last_response
        last_response = data.hex()
        logger.info(f"MAC test 收到通知: {last_response}")
        notification_event.set()

    if _ble_state.get("notify_started"):
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False

    await client.start_notify(notify_uuid, notify_handler)
    _ble_state["notify_started"] = True
    logger.info("已启用通知监听")

    try:
        logger.info(f"发送MAC修改指令: {command}")
        try:
            await asyncio.wait_for(
                client.write_gatt_char(write_uuid, bytes.fromhex(str(command)), response=True),
                timeout=COMMAND_TIMEOUT
            )
        except Exception as e:
            raise RuntimeError(f"MAC修改指令发送失败: {str(e)}")

        try:
            await asyncio.wait_for(notification_event.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            last_response = None
            logger.warning("MAC修改通知超时")

        logger.info(f"MAC修改响应: {last_response}")

        if last_response != expected_response:
            return {
                "status": "wrong_response",
                "response": last_response,
                "expected": expected_response,
                "mac_changed": False
            }

        if not (reset_command and last_response == "010101"):
            if not should_change:
                logger.info(f"非法指令验证通过: 响应={last_response}, MAC未改变")
            return {
                "status": "success",
                "response": last_response,
                "new_mac": target_mac,
                "original_mac": original_mac,
                "change_expected": should_change,
                "mac_changed": True,
                "found_devices": 0,
                "current_mac": _ble_state["device_config"]["mac"]
            }

        logger.info(f"发送复位指令: {reset_command}")
        try:
            await asyncio.wait_for(
                client.write_gatt_char(write_uuid, bytes.fromhex(reset_command), response=True),
                timeout=COMMAND_TIMEOUT
            )
        except Exception as e:
            logger.warning(f"复位指令发送失败（可能设备已复位）: {str(e)}")

        try:
            await client.disconnect()
        except Exception:
            pass
        _ble_state["client"] = None
        _ble_state["notify_started"] = False
        _ble_state["notification_queue"] = []
        logger.info("等待设备复位...")
        await asyncio.sleep(3)

        if should_change:
            _ble_state["device_config"]["mac"] = target_mac
            logger.info(f"已更新全局MAC地址为: {target_mac}")
        else:
            _ble_state["device_config"]["mac"] = original_mac
            logger.info(f"保持原始MAC地址: {original_mac}")

        scan_mac = target_mac if should_change else original_mac
        logger.info(f"扫描验证MAC: {scan_mac}")

        found_devices = []

        def scan_callback(device, _):
            if device.address.lower() == scan_mac.lower():
                found_devices.append(device)

        scanner = BleakScanner(scan_callback)
        await scanner.start()
        await asyncio.sleep(scan_duration)
        await scanner.stop()

        found = len(found_devices) > 0
        mac_changed = found if should_change else not found

        result = {
            "status": "success",
            "response": last_response,
            "new_mac": target_mac,
            "original_mac": original_mac,
            "change_expected": should_change,
            "mac_changed": mac_changed,
            "found_devices": len(found_devices),
            "current_mac": _ble_state["device_config"]["mac"]
        }

        return result

    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False


async def ble_time_sync(**kwargs):
    scan_timeout = kwargs.get("scan_timeout", 10)
    max_scan_attempts = kwargs.get("max_scan_attempts", 3)
    max_verify_attempts = kwargs.get("max_verify_attempts", 3)

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    target_mac = device_config.get("mac")
    write_uuid = device_config.get("write_uuid")

    if not target_mac:
        raise ValueError("ble::time_sync 需要先执行 ble::connect")

    async def scan_and_check():
        for attempt in range(1, max_scan_attempts + 1):
            logger.info(f"扫描设备尝试 {attempt}/{max_scan_attempts}")
            found_status = None

            def scan_callback(device, advertisement_data):
                nonlocal found_status
                if device.address.upper() != target_mac.upper():
                    return
                if found_status is not None:
                    return

                logger.info(f"发现设备: {device.address}, RSSI: {device.rssi}")

                mfr_data = None
                if hasattr(advertisement_data, 'manufacturer_data'):
                    mfr_data = advertisement_data.manufacturer_data

                if not mfr_data or 0x5356 not in mfr_data:
                    return

                data_bytes = mfr_data[0x5356]
                if len(data_bytes) < 16:
                    return

                status_byte = data_bytes[6]
                time_sync_flag = (status_byte >> 2) & 0x01
                timezone = (status_byte >> 3) & 0x1F
                work_mode = status_byte & 0x03

                mode_names = {0: "无效", 1: "仓储", 2: "性能", 3: "省电"}
                logger.info(
                    f"时区={timezone}, 时间同步={'已同步' if time_sync_flag else '未同步'}, "
                    f"工作模式={work_mode}({mode_names.get(work_mode, '未知')})"
                )

                found_status = {
                    "time_synced": time_sync_flag == 1,
                    "timezone": timezone,
                    "work_mode": work_mode,
                    "status_byte": status_byte
                }

            try:
                scanner = BleakScanner(scan_callback)
                await scanner.start()
                await asyncio.sleep(scan_timeout)
                await scanner.stop()

                if found_status:
                    return found_status
            except Exception as e:
                logger.error(f"第 {attempt} 次扫描失败: {e}")

            logger.warning(f"第 {attempt} 次扫描未找到目标设备")
            if attempt < max_scan_attempts:
                await asyncio.sleep(2)

        return None

    def encode_rtc():
        now = datetime.now()
        year = now.year - 2025
        month = now.month
        day = now.day
        hour = now.hour
        minute = now.minute
        second = now.second

        if not (0 <= year <= 31):
            raise ValueError(f"年份超出范围: {year}")
        if not (1 <= month <= 12):
            raise ValueError(f"月份超出范围: {month}")
        if not (1 <= day <= 31):
            raise ValueError(f"日期超出范围: {day}")

        rtc = (
            (1 << 31) |
            (year << 26) |
            (month << 22) |
            (day << 17) |
            (hour << 12) |
            (minute << 6) |
            second
        )
        logger.info(f"RTC编码: {now.strftime('%Y%m%d%H%M%S')} -> 0x{rtc:08X}")
        return rtc

    logger.info("=== 步骤1: 检查设备时间同步状态 ===")
    sync_status = await scan_and_check()

    if sync_status is None:
        return {"time_synced": False, "error": "无法获取设备状态"}

    if sync_status["time_synced"]:
        logger.info("设备时间已同步，无需操作")
        return {"time_synced": True, "status": "already_synced", **sync_status}

    logger.info("设备时间未同步，开始同步流程...")

    if not client or not client.is_connected:
        logger.info("=== 步骤2: 连接设备 ===")
        try:
            client = BleakClient(target_mac, timeout=CONNECTION_TIMEOUT)
            await client.connect()
            _ble_state["client"] = client
        except Exception as e:
            return {"time_synced": False, "error": f"连接失败: {str(e)}"}

    logger.info("=== 步骤3: 发送时间同步指令 ===")
    rtc = encode_rtc()
    command = "03060714" + f"{rtc:08X}"
    logger.info(f"发送指令: {command}")

    for attempt in range(1, 4):
        try:
            await asyncio.wait_for(
                client.write_gatt_char(write_uuid, bytes.fromhex(command), response=True),
                timeout=COMMAND_TIMEOUT
            )
            logger.info("时间同步指令发送成功")
            break
        except Exception as e:
            if attempt == 3:
                return {"time_synced": False, "error": f"发送失败: {str(e)}"}
            logger.warning(f"发送失败[{attempt}/3]: {e}，重试...")
            await asyncio.sleep(1)

    await asyncio.sleep(3)
    try:
        await client.disconnect()
    except Exception:
        pass
    _ble_state["client"] = None
    logger.info("等待设备广播更新...")
    await asyncio.sleep(5)

    logger.info("=== 步骤4: 验证时间同步结果 ===")
    for attempt in range(1, max_verify_attempts + 1):
        logger.info(f"验证尝试 {attempt}/{max_verify_attempts}")
        new_status = await scan_and_check()
        if new_status and new_status["time_synced"]:
            logger.info("时间同步成功！")
            return {"time_synced": True, "status": "synced_successfully", **new_status}
        if attempt < max_verify_attempts:
            await asyncio.sleep(5)

    return {"time_synced": False, "error": "验证失败，设备仍未同步"}


async def ble_mode_switch(**kwargs):
    command = kwargs.get("command")
    expected_mode = kwargs.get("expected_mode")
    verify_timeout = kwargs.get("verify_timeout", 30)
    scan_attempts = kwargs.get("scan_attempts", 5)

    if not command or not expected_mode:
        raise ValueError("ble::mode_switch 缺少必填参数: command, expected_mode")

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    target_mac = device_config.get("mac")
    write_uuid = device_config.get("write_uuid")
    notify_uuid = device_config.get("notify_uuid")

    if not target_mac:
        raise ValueError("ble::mode_switch 需要先执行 ble::connect")

    if not client or not client.is_connected:
        logger.info("=== 连接设备 ===")
        try:
            client = BleakClient(target_mac, timeout=CONNECTION_TIMEOUT)
            await client.connect()
            _ble_state["client"] = client
        except Exception as e:
            return {"mode_switched": False, "error": f"连接失败: {str(e)}"}

    logger.info(f"=== 发送模式切换指令: {command} ===")

    notification_event = asyncio.Event()
    last_response = None

    def notify_handler(sender, data):
        nonlocal last_response
        last_response = data.hex()
        logger.info(f"模式切换收到通知: {last_response}")
        notification_event.set()

    if _ble_state.get("notify_started"):
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False

    await client.start_notify(notify_uuid, notify_handler)
    _ble_state["notify_started"] = True

    try:
        try:
            await asyncio.wait_for(
                client.write_gatt_char(write_uuid, bytes.fromhex(str(command)), response=True),
                timeout=COMMAND_TIMEOUT
            )
            logger.info(f"指令发送成功: {command}")
        except Exception as e:
            return {"mode_switched": False, "error": f"发送失败: {str(e)}"}

        try:
            await asyncio.wait_for(notification_event.wait(), timeout=5.0)
            logger.info(f"收到模式切换响应: {last_response}")
        except asyncio.TimeoutError:
            logger.warning("模式切换响应超时")
            last_response = None

        if last_response != "010101":
            logger.error(f"响应异常: {last_response}")
            return {"mode_switched": False, "error": f"响应异常: {last_response}"}

        logger.info(f"指令执行成功, 响应: {last_response}")
    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False

    try:
        await client.disconnect()
    except Exception:
        pass
    _ble_state["client"] = None

    logger.info(f"=== 扫描验证模式: {expected_mode} ===")
    await asyncio.sleep(3)

    for attempt in range(1, scan_attempts + 1):
        logger.info(f"验证尝试 {attempt}/{scan_attempts}")
        found_mode = None

        def scan_callback(device, advertisement_data):
            nonlocal found_mode
            if device.address.upper() != target_mac.upper():
                return
            if found_mode is not None:
                return

            mfr_data = None
            if hasattr(advertisement_data, 'manufacturer_data'):
                mfr_data = advertisement_data.manufacturer_data

            if not mfr_data or 0x5356 not in mfr_data:
                return

            data_bytes = mfr_data[0x5356]
            if len(data_bytes) < 7:
                return

            status_byte = data_bytes[6]
            work_mode = status_byte & 0x03
            mode_names = {0: "无效值", 1: "仓储模式", 2: "性能模式", 3: "省电模式"}
            found_mode = mode_names.get(work_mode, "未知模式")

        try:
            scanner = BleakScanner(scan_callback)
            await scanner.start()
            await asyncio.sleep(verify_timeout)
            await scanner.stop()

            if found_mode:
                logger.info(f"检测到设备模式: {found_mode}")
                if found_mode == expected_mode:
                    logger.info(f"模式切换验证通过: {expected_mode}")
                    return {"mode_switched": True, "current_mode": found_mode, "attempt": attempt}
                else:
                    logger.info(f"当前模式: {found_mode}, 期望: {expected_mode}")
            else:
                logger.warning("未检测到目标设备的厂商数据")
        except Exception as e:
            logger.warning(f"扫描验证失败: {e}")

        if attempt < scan_attempts:
            await asyncio.sleep(5)

    return {"mode_switched": False, "error": f"验证超时，未检测到{expected_mode}"}


async def ble_read_history(**kwargs):
    """
    读取历史数据 step
    语法: ble::read_history
    参数:
        timeout: 等待超时(秒)，默认30
    流程: 发送 03020614 → 等待 BB 数据包 → 解析 → 返回记录
    """
    timeout = kwargs.get("timeout", 30)

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    write_uuid = device_config.get("write_uuid")
    notify_uuid = device_config.get("notify_uuid")

    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    history_records = []
    notification_event = asyncio.Event()

    def history_handler(sender, data):
        if len(data) >= 2 and data[0] == 0xBB:
            logger.info(f"收到历史数据包: {len(data)}字节")

            # 解析时间戳（第5-8字节）
            ts_str = "unknown"
            if len(data) >= 8:
                ts_bytes = data[4:8]
                rtc = int.from_bytes(ts_bytes, byteorder='big')
                year = (rtc >> 26) & 0x1F
                month = (rtc >> 22) & 0x0F
                day = (rtc >> 17) & 0x1F
                hour = (rtc >> 12) & 0x1F
                minute = (rtc >> 6) & 0x3F
                second = rtc & 0x3F
                calibrate = (rtc >> 31) & 0x01
                if calibrate == 1:
                    year += 2025
                    ts_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"

            # 查找 BD 数据段并解析
            hex_data = data.hex().upper()
            bd_idx = hex_data.find('BD')
            if bd_idx >= 0:
                bd_bytes = data[bd_idx // 2:]
                data_points = (len(bd_bytes) - 3) // 11
                for i in range(data_points):
                    offset = 3 + i * 11
                    if offset + 11 > len(bd_bytes):
                        break
                    dp = bd_bytes[offset:offset + 11]

                    # 温湿度
                    temp_hum = int.from_bytes(dp[0:2], byteorder='big')
                    hum = temp_hum & 0x7F
                    temp_bits = (temp_hum >> 7) & 0x1FF
                    bit7 = (temp_bits >> 2) & 0x01
                    temp_x = temp_bits >> 2
                    temp = temp_x / 10.0 + 20.0 if bit7 == 1 else temp_x / 10.0

                    # 活动量
                    activity = int.from_bytes(dp[2:4], byteorder='big')
                    if activity == 65535:
                        activity = None

                    record = {
                        "timestamp": ts_str,
                        "temperature": round(temp, 1),
                        "humidity": hum,
                        "activity": activity,
                        "intensity": dp[4],
                        "fatigue": dp[5],
                        "stress": dp[6]
                    }
                    history_records.append(record)
                    logger.info(
                        f"历史记录 #{len(history_records)} | {ts_str} | "
                        f"温度={temp:.1f}°C | 湿度={hum}% | 活动量={activity}"
                    )

            notification_event.set()

    # 启用通知
    if _ble_state.get("notify_started"):
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
    await client.start_notify(notify_uuid, history_handler)
    _ble_state["notify_started"] = True

    try:
        # 发送读取指令
        command = "03020614"
        logger.info(f"发送读取历史数据指令: {command}")
        await asyncio.wait_for(
            client.write_gatt_char(write_uuid, bytes.fromhex(command), response=True),
            timeout=COMMAND_TIMEOUT
        )

        # 等待数据
        logger.info(f"等待历史数据 (timeout={timeout}秒)...")
        start_time = asyncio.get_event_loop().time()
        last_count = 0

        while asyncio.get_event_loop().time() - start_time < timeout:
            notification_event.clear()
            try:
                await asyncio.wait_for(notification_event.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                if len(history_records) > last_count:
                    last_count = len(history_records)
                    continue
                break

            if len(history_records) > last_count:
                last_count = len(history_records)
    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass

    logger.info(f"共读取 {len(history_records)} 条历史记录")
    return {
        "total_records": len(history_records),
        "records": history_records
    }


def get_ble_state():
    return _ble_state


def reset_ble_state():
    global _ble_state
    config = _ble_state.get("device_config")
    _ble_state = {
        "client": None,
        "device_config": config,
        "notification_queue": [],
        "notification_event": None,
        "notify_started": False
    }