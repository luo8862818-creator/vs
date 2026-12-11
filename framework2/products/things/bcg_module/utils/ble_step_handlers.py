#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BLE step handlers for pytest-yaml-sanmu (BCG项目)
提供 ble::connect, ble::write, ble::disconnect, ble::scan, ble::notify, ble::bcg_mac_test, ble::bcg_read_data, ble::bcg_time_sync, u::sleep 九个step类型
"""

import asyncio
import logging
import statistics
import struct
from datetime import datetime, timedelta, timezone
from bleak import BleakClient, BleakScanner

logger = logging.getLogger(__name__)

CONNECTION_TIMEOUT = 15.0
COMMAND_TIMEOUT = 8.0
MAX_RETRIES = 5
RETRY_DELAY = 3.0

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

            logger.info(f"BLE连接成功: {mac} (尝试 {attempt}/{max_retries})")
            _ble_state["client"] = client

            if notify_uuid:
                queue = _ble_state["notification_queue"]
                event = _ble_state["notification_event"]

                def cache_handler(sender, data):
                    hex_data = data.hex().upper()
                    if hex_data.startswith("06"):
                        return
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
        hex_data = data.hex().upper()
        if hex_data.startswith("06"):
            return
        last_response = hex_data
        logger.info(f"收到通知: {hex_data}")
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
            elif collect == "sleep_test":
                local_name = advertisement_data.local_name or device.name or "N/A"
                if local_name == "N/A":
                    broadcast_type = "定位广播"
                elif "BM01" in local_name:
                    broadcast_type = "可连接广播"
                else:
                    broadcast_type = "未知广播"
                    logger.debug(f"未知广播类型: local_name='{local_name}', device.name='{device.name}'")

                readings.append({
                    "timestamp": timestamp,
                    "time_since_start": (timestamp - readings[0]["timestamp"]).total_seconds() if readings else 0,
                    "rssi": advertisement_data.rssi,
                    "broadcast_type": broadcast_type,
                    "local_name": local_name,
                    "device_name": device.name or "N/A"
                })

                if len(readings) > 1 and readings[-2]["broadcast_type"] != broadcast_type:
                    logger.info(f"广播类型切换: {readings[-2]['broadcast_type']} → {broadcast_type}")

    scanner = BleakScanner(callback)
    await scanner.start()

    try:
        start_time = datetime.now()
        last_log = start_time

        while (datetime.now() - start_time) < timedelta(seconds=duration):
            await asyncio.sleep(0.5)

            if (datetime.now() - last_log) >= timedelta(seconds=10):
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

    elif collect == "sleep_test":
        broadcast_stats = {}
        for r in readings:
            btype = r["broadcast_type"]
            if btype not in broadcast_stats:
                broadcast_stats[btype] = []
            broadcast_stats[btype].append(r)

        total_duration = duration
        active_end = 0
        has_sleep = False
        has_both_types = len(broadcast_stats) >= 2

        for btype, entries in broadcast_stats.items():
            if len(entries) >= 2:
                start_t = entries[0]["time_since_start"]
                end_t = entries[-1]["time_since_start"]
                active_end = max(active_end, end_t)
                logger.info(f"{btype}: {start_t:.1f}s - {end_t:.1f}s (持续 {end_t - start_t:.1f}s, {len(entries)}次)")

        sleep_duration = total_duration - active_end
        has_sleep = sleep_duration > 10

        if has_sleep:
            logger.info(f"设备已进入休眠: 活跃时间 {active_end:.1f}s, 休眠时间 {sleep_duration:.1f}s")
        else:
            logger.warning(f"设备可能未进入休眠: 活跃时间 {active_end:.1f}s")

        result = {
            "mac": mac,
            "samples": len(readings),
            "total_duration": total_duration,
            "active_duration": round(active_end, 1),
            "sleep_duration": round(sleep_duration, 1),
            "sleep_detected": has_sleep,
            "has_both_types": has_both_types,
            "broadcast_stats": {k: len(v) for k, v in broadcast_stats.items()}
        }

    logger.info(f"扫描完成: {mac}, 样本数: {len(readings)}")
    return result


async def ble_bcg_mac_test(**kwargs):
    command = kwargs.get("command")
    target_mac = kwargs.get("target_mac")
    expected_response = kwargs.get("expected_response")
    reset_command = kwargs.get("reset_command")
    should_change = kwargs.get("should_change", False)
    scan_duration = kwargs.get("scan_duration", 10)

    if isinstance(should_change, str):
        should_change = should_change.lower() == "true"

    if not command or not target_mac:
        raise ValueError("ble::bcg_mac_test 缺少必填参数: command, target_mac")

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
        hex_data = data.hex().upper()
        if hex_data.startswith("06"):
            return
        last_response = hex_data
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

    try:
        logger.info(f"发送MAC修改指令: {command}")
        await asyncio.wait_for(
            client.write_gatt_char(write_uuid, bytes.fromhex(str(command)), response=False),
            timeout=COMMAND_TIMEOUT
        )

        try:
            await asyncio.wait_for(notification_event.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            last_response = None
            logger.warning("MAC修改通知超时")

        logger.info(f"MAC修改响应: {last_response}")

        if last_response != expected_response:
            return {
                "mac_changed": False,
                "error": f"响应异常: 期望={expected_response}, 实际={last_response}",
                "response": last_response
            }

        if not should_change:
            logger.info("非法地址验证通过")
            return {"mac_changed": True, "status": "illegal_rejected", "response": last_response}

        if reset_command:
            logger.info(f"发送复位指令: {reset_command}")
            try:
                await asyncio.wait_for(
                    client.write_gatt_char(write_uuid, bytes.fromhex(reset_command), response=False),
                    timeout=COMMAND_TIMEOUT
                )
            except Exception as e:
                logger.warning(f"复位指令发送失败: {e}")

        try:
            await client.disconnect()
        except Exception:
            pass
        _ble_state["client"] = None
        _ble_state["notify_started"] = False

        logger.info("等待设备重启...")
        await asyncio.sleep(8)

        logger.info(f"扫描验证MAC: {target_mac}")
        found = False
        for attempt in range(3):
            try:
                devices = await BleakScanner.discover(timeout=scan_duration)
                for d in devices:
                    if d.address.upper() == target_mac.upper():
                        found = True
                        logger.info(f"找到设备: {d.address}")
                        break
                if found:
                    break
            except Exception as e:
                logger.warning(f"扫描失败: {e}")
            if attempt < 2:
                await asyncio.sleep(3)

        if found:
            _ble_state["device_config"]["mac"] = target_mac
            logger.info(f"已更新全局MAC: {target_mac}")
            return {
                "mac_changed": True,
                "status": "success",
                "new_mac": target_mac,
                "original_mac": original_mac,
                "response": last_response
            }
        else:
            _ble_state["device_config"]["mac"] = original_mac
            logger.warning(f"未找到设备，恢复原始MAC: {original_mac}")
            return {
                "mac_changed": False,
                "status": "not_found",
                "new_mac": target_mac,
                "original_mac": original_mac,
                "response": last_response
            }

    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False


async def ble_bcg_read_data(**kwargs):
    """
    BCG 读取历史数据 step
    语法: ble::bcg_read_data
    参数:
        timeout: 等待超时(秒)，默认120
    """
    timeout = kwargs.get("timeout", 120)

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    write_uuid = device_config.get("write_uuid")
    notify_uuid = device_config.get("notify_uuid")

    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    history_records = []
    periodic_data = []
    battery_data = []
    restart_data = []
    reading_complete = asyncio.Event()
    algorithm_count = 0
    output_lines = []

    def log_and_save(msg):
        logger.info(msg)
        output_lines.append(msg)

    def parse_periodic(data, offset, with_rtc=False):
        if with_rtc:
            if len(data) - offset < 21:
                return offset, None
            pkt_index = struct.unpack('>H', data[offset+1:offset+3])[0]
            unix_ts = struct.unpack('>I', data[offset+3:offset+7])[0]
            hr = data[offset+7]
            rr = data[offset+8]
            sq = data[offset+9]
            ms = data[offset+10]
            ss = data[offset+11] & 0x0F
            ai = data[offset+13]
            hbp = data[offset+19]
            lbp = data[offset+20]
            ts_str = datetime.fromtimestamp(unix_ts, tz=timezone.utc).astimezone(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
            record = f"  [周期RTC] 序号={pkt_index}, 时间={ts_str}, HR={hr}, RR={rr}, 质量={sq}, 压力={ms}, 睡眠={ss}, 活动强度={ai}, HPB={hbp}, LBP={lbp}"
            periodic_data.append({"index": pkt_index, "timestamp": ts_str, "hr": hr, "rr": rr, "quality": sq, "stress": ms, "sleep": ss, "activity": ai, "hbp": hbp, "lbp": lbp})
            return offset + 21, record
        else:
            if len(data) - offset < 17:
                return offset, None
            pkt_index = struct.unpack('>H', data[offset+1:offset+3])[0]
            hr = data[offset+3]
            rr = data[offset+4]
            sq = data[offset+5]
            ms = data[offset+6]
            ss = data[offset+7] & 0x0F
            ai = data[offset+9]
            hbp = data[offset+15]
            lbp = data[offset+16]
            record = f"  [周期] 序号={pkt_index}, HR={hr}, RR={rr}, 质量={sq}, 压力={ms}, 睡眠={ss}, 活动强度={ai}, HPB={hbp}, LBP={lbp}"
            periodic_data.append({"index": pkt_index, "hr": hr, "rr": rr, "quality": sq, "stress": ms, "sleep": ss, "activity": ai, "hbp": hbp, "lbp": lbp})
            return offset + 17, record

    def parse_battery(data, offset):
        if len(data) - offset < 4:
            return offset, None
        level = data[offset+1]
        voltage = struct.unpack('>H', data[offset+2:offset+4])[0]
        record = f"  [电池] 电量={level}%, 电压={voltage}mV"
        battery_data.append({"level": level, "voltage": voltage})
        return offset + 4, record

    def parse_restart(data, offset):
        if len(data) - offset < 2:
            return offset, None
        restart_type = data[offset+1]
        names = {1: "蓝牙出错", 2: "翻转/侧翻", 3: "广播启动5次失败", 4: "蓝牙未准备好", 5: "ADC停摆", 6: "24小时定时重启", 7: "48小时定时重启", 8: "命令重启", 9: "在位时翻转", 10: "看门狗重启", 11: "OTA完成"}
        record = f"  [重启] 类型={restart_type} ({names.get(restart_type, '未知')})"
        restart_data.append({"type": restart_type, "name": names.get(restart_type, "未知")})
        return offset + 2, record

    def history_handler(sender, data):
        nonlocal algorithm_count
        if len(data) == 0:
            return
        first_byte = data[0]
        if first_byte == 0x06:
            algorithm_count += 1
            return
        if first_byte == 0xE3:
            hex_data = data.hex().upper()
            log_and_save(f"\n{'─'*60}")
            log_and_save(f"📦 数据包 ({len(data)}字节): {hex_data[:80]}{'...' if len(hex_data) > 80 else ''}")

            if len(data) >= 7:
                cmd_resp = data[0]
                length = data[1]
                code = data[2]
                end_reason = data[3]
                output_type = data[4]
                pkt_index = struct.unpack('>H', data[5:7])[0]
                end_names = {0x63: "文件已找完", 0x68: "数据包满", 0x6B: "数据块结束", 0x6C: "SLOT遍历完"}
                out_names = {0x10: "内存块(继续)", 0x20: "内存块(结束)", 0x50: "查询结束"}
                log_and_save(f"  包头: CMD=0x{cmd_resp:02X}, Len={length}, Code=0x{code:02X}, 结束={end_names.get(end_reason, hex(end_reason))}, 输出={out_names.get(output_type, hex(output_type))}, 包序号={pkt_index}")

                if output_type == 0x50:
                    reading_complete.set()
                    log_and_save("  ✅ 数据读取完成")

            data_offset = 7
            if len(data) - data_offset >= 2:
                preamble = struct.unpack('>H', data[data_offset:data_offset+2])[0]
                if preamble == 0xABCD and len(data) - data_offset >= 25:
                    start_time = struct.unpack('>I', data[data_offset+10:data_offset+14])[0]
                    end_time = struct.unpack('>I', data[data_offset+14:data_offset+18])[0]
                    storage_period = data[data_offset+18]
                    start_ts = datetime.fromtimestamp(start_time, tz=timezone.utc).astimezone(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
                    end_ts = datetime.fromtimestamp(end_time, tz=timezone.utc).astimezone(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
                    log_and_save(f"  数据块头: 开始={start_ts}, 结束={end_ts}, 存储周期={storage_period}分钟")
                    data_offset += 25

            item_count = 0
            while data_offset < len(data):
                if data_offset >= len(data):
                    break
                pkt_type = data[data_offset]
                if pkt_type == 0x11:
                    data_offset, record = parse_periodic(data, data_offset, with_rtc=True)
                elif pkt_type == 0x10:
                    data_offset, record = parse_periodic(data, data_offset, with_rtc=False)
                elif pkt_type == 0x61:
                    data_offset, record = parse_battery(data, data_offset)
                elif pkt_type == 0x77:
                    data_offset, record = parse_restart(data, data_offset)
                else:
                    break
                if record:
                    log_and_save(record)
                    item_count += 1
                else:
                    break

            log_and_save(f"  共解析 {item_count} 个数据项")
            history_records.append({"length": len(data), "items": item_count})

    if _ble_state.get("notify_started"):
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
    await client.start_notify(notify_uuid, history_handler)
    _ble_state["notify_started"] = True

    try:
        command = "E30112"
        logger.info(f"发送读取数据指令: {command}")
        await asyncio.wait_for(
            client.write_gatt_char(write_uuid, bytes.fromhex(command), response=False),
            timeout=COMMAND_TIMEOUT
        )

        logger.info(f"等待数据 (timeout={timeout}秒)...")
        try:
            await asyncio.wait_for(reading_complete.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            log_and_save(f"\n⚠ 数据读取超时，已收到 {len(history_records)} 个数据包")

    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False

    log_and_save(f"\n{'='*60}")
    log_and_save(f"📊 统计汇总")
    log_and_save(f"{'='*60}")
    log_and_save(f"数据包总数: {len(history_records)}")
    log_and_save(f"周期数据: {len(periodic_data)} 条")
    log_and_save(f"电池数据: {len(battery_data)} 条")
    log_and_save(f"重启记录: {len(restart_data)} 条")
    log_and_save(f"过滤算法包: {algorithm_count} 个")

    if periodic_data:
        rtc_data = [d for d in periodic_data if "timestamp" in d]
        if rtc_data:
            log_and_save(f"时间范围: {rtc_data[0]['timestamp']} ~ {rtc_data[-1]['timestamp']}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"bcg_read_data_{timestamp}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    logger.info(f"数据已保存到: {filename}")

    return {
        "total_records": len(history_records),
        "periodic_count": len(periodic_data),
        "battery_count": len(battery_data),
        "restart_count": len(restart_data),
        "filename": filename
    }


async def ble_bcg_time_sync(**kwargs):
    """
    BCG 时间同步 step
    语法: ble::bcg_time_sync
    参数:
        timeout: 等待超时(秒)，默认5
    """
    timeout = kwargs.get("timeout", 5.0)

    client = _ble_state.get("client")
    device_config = _ble_state.get("device_config", {})
    write_uuid = device_config.get("write_uuid")
    notify_uuid = device_config.get("notify_uuid")

    if not client or not client.is_connected:
        raise ConnectionError("BLE未连接，请先执行 ble::connect")

    response_received = asyncio.Event()
    last_response = None
    algorithm_count = 0

    def notify_handler(sender, data):
        nonlocal last_response, algorithm_count
        if len(data) == 0:
            return
        first_byte = data[0]
        if first_byte == 0x06:
            algorithm_count += 1
            return
        if first_byte == 0xE3:
            last_response = data
            logger.info(f"收到时间同步响应: {data.hex().upper()}")
            response_received.set()

    if _ble_state.get("notify_started"):
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
    await client.start_notify(notify_uuid, notify_handler)
    _ble_state["notify_started"] = True

    try:
        now_utc = datetime.now(timezone.utc)
        unix_timestamp = int(now_utc.timestamp())
        timezone_code = 0x20

        command = bytearray()
        command.append(0xE3)
        command.append(6)
        command.append(0x13)
        command.append(timezone_code)
        command.extend(struct.pack('>I', unix_timestamp))

        logger.info(f"发送时间同步指令: {command.hex().upper()}")
        logger.info(f"  Unix时间戳: {unix_timestamp}, 时区码: 0x{timezone_code:02X}")

        await asyncio.wait_for(
            client.write_gatt_char(write_uuid, bytes(command), response=False),
            timeout=COMMAND_TIMEOUT
        )

        logger.info(f"等待时间同步响应...")
        try:
            await asyncio.wait_for(response_received.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning(f"时间同步响应超时，过滤了 {algorithm_count} 个算法包")
            return {"success": False, "error": "等待响应超时", "algorithm_packets": algorithm_count}

        if last_response is None or len(last_response) < 4:
            return {"success": False, "error": "无效响应", "algorithm_packets": algorithm_count}

        status = last_response[3]
        success = status == 0x00

        logger.info(f"时间同步{'成功' if success else '失败'}: 状态=0x{status:02X}")
        return {
            "success": success,
            "status_code": status,
            "algorithm_packets": algorithm_count,
            "unix_timestamp": unix_timestamp
        }

    finally:
        try:
            await client.stop_notify(notify_uuid)
        except Exception:
            pass
        _ble_state["notify_started"] = False


async def u_sleep(**kwargs):
    seconds = kwargs.get("seconds", 1)
    logger.info(f"等待 {seconds} 秒")
    await asyncio.sleep(seconds)
    return {"slept": seconds}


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