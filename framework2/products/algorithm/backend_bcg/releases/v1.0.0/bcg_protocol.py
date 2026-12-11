# -*- coding: utf-8 -*-
"""VS-BM03-4X BCG 模组数据包解析（协议 V1.0.3，第 3.5.1 节）。

设备向主机上报的数据包格式：
    TYPE(1 字节) + LENGTH(1 字节) + VALUE(LENGTH 字节)

LENGTH = 包序号及以后数据的字节数（波形类包）。
支持的包类型：
    0x00  设备信息及工作参数数据
    0x01  心率波形数据（BCG 原始波形，两字节大端无符号数 / 点）
    0x02  加速度数据（六点字节 / 点：X/Y/Z 各两字节大端有符号数，单位 mg）
    0x03  电量信息数据包
    0x04  呼吸波形数据（两字节大端无符号数 / 点）
    0x05  体动传感器数据（两字节大端无符号数 / 点）
    0x06  算法计算结果数据包（心率 / 呼吸 / 信号质量 / 在位状态等）

设备 BCG 信号采集频率默认 64 Hz（3.4.1 节 PARAM_CODE_BCG_FREQ=0x09
可配 64 / 128 / 256 Hz），喂入算法前须用 SetFs 设定一致的采样率。
"""
from __future__ import annotations

import re

__all__ = ["parse_hex", "parse_stream", "ProtocolError"]

# 波形类包：LENGTH = 1(包序号) + 每点字节数 × 点数
_WAVE2_TYPES = (0x01, 0x04, 0x05)   # 两字节大端无符号 / 点


class ProtocolError(ValueError):
    """报文格式错误。"""


def _u16be(b, i):
    return (b[i] << 8) | b[i + 1]


def _s16be(b, i):
    v = (b[i] << 8) | b[i + 1]
    return v - 0x10000 if v >= 0x8000 else v


def parse_hex(s):
    """解析 hex 字符串（允许空格 / 换行 / 0x 前缀），可含多个拼接的数据包。

    返回 packet dict 列表，见 parse_stream。
    """
    if not isinstance(s, str):
        raise ProtocolError("data 必须是 hex 字符串")
    h = re.sub(r"[^0-9a-fA-F]", "", s)
    if not h:
        raise ProtocolError("data 为空或不含 hex 字符")
    if len(h) % 2:
        raise ProtocolError("hex 长度为奇数（%d），报文不完整" % len(h))
    return parse_stream(bytes.fromhex(h))


def parse_stream(data):
    """解析字节流（可含多个拼接的数据包），返回 packet dict 列表。

    每个 dict 公共字段：
        type    包类型（int）
        seq     包序号（无序号字段的包为 None）
    按类型附带：
        type 0x01/0x04/0x05:  wave   list[float] 波形数据点
        type 0x02:            accel  list[(x, y, z)] 加速度点（mg）
        type 0x03:            battery_pct / battery_mv
        type 0x06:            algo   dict（心率 / 呼吸 / 信号质量等，
                                     字段按包实际长度尽力解析）
    """
    pkts = []
    i, n = 0, len(data)
    while i < n:
        if i + 2 > n:
            raise ProtocolError("尾部残留 %d 字节，不足包头" % (n - i))
        t, ln = data[i], data[i + 1]
        if i + 2 + ln > n:
            raise ProtocolError(
                "包不完整: type=0x%02X length=%d，剩余仅 %d 字节"
                % (t, ln, n - i - 2))
        pkts.append(_parse_packet(t, data[i + 2:i + 2 + ln]))
        i += 2 + ln
    return pkts


def _parse_packet(t, body):
    """body = LENGTH 字段之后的内容（不含 TYPE / LENGTH）。"""
    p = {"type": t, "seq": None}
    if t in _WAVE2_TYPES:                       # 心率 / 呼吸 / 体动波形
        if len(body) < 1 or (len(body) - 1) % 2:
            raise ProtocolError("type=0x%02X 波形长度异常（%d）" % (t, len(body)))
        p["seq"] = body[0]
        p["wave"] = [float(_u16be(body, i)) for i in range(1, len(body), 2)]
    elif t == 0x02:                             # 加速度：包序号 + 6 字节/点
        if len(body) < 1 or (len(body) - 1) % 6:
            raise ProtocolError("加速度包长度异常（%d）" % len(body))
        p["seq"] = body[0]
        p["accel"] = [(_s16be(body, i), _s16be(body, i + 2), _s16be(body, i + 4))
                      for i in range(1, len(body), 6)]
    elif t == 0x03:                             # 电量
        if len(body) < 3:
            raise ProtocolError("电量包长度异常（%d）" % len(body))
        p["battery_pct"] = body[0]
        p["battery_mv"] = _u16be(body, 1)
    elif t == 0x06:                             # 设备端算法结果
        p["algo"] = _parse_algo(body)
    elif t == 0x00:                             # 设备信息（参数组合不在此展开）
        p["raw"] = body.hex()
    else:
        p["raw"] = body.hex()                   # 未知类型：保留原文，不报错
    return p


def _parse_algo(b):
    """TYPE=0x06 算法计算结果（3.5.1.7）；按实际长度尽力解析。"""
    a = {}
    if len(b) >= 1:
        a["bed_state"] = b[0]          # 在位状态
    if len(b) >= 2:
        a["signal_quality"] = b[1]     # 信号质量 0-100，>=55 视为良好
    if len(b) >= 3:
        a["hr"] = b[2]                 # 心率，输出范围 50-200
    if len(b) >= 4:
        a["resp"] = b[3]               # 呼吸，输出范围 0-100
    if len(b) >= 5:
        a["stress"] = b[4]             # 精神压力指数 0-10
    if len(b) >= 6:
        a["sleep_state"] = b[5]        # 睡眠状态
    if len(b) >= 8:
        a["activity_seq"] = b[6]       # 活动强度：序号 + 强度值 0-10
        a["activity"] = b[7]
    if len(b) >= 9:
        a["hr_wave_strength"] = b[8]   # 心率信号波动强度
    if len(b) >= 10:
        a["resp_wave_strength"] = b[9]  # 呼吸信号波动强度
    if len(b) >= 11:
        a["sleep_stage"] = b[10]       # 0 清醒 / 1 快速眼动 / 2 浅睡 / 3 深睡
    if len(b) >= 12:
        a["piezo_state"] = b[11]       # 0 未知 / 1 无人 / 2 安静 / 3 体动
    if len(b) >= 13:
        a["piezo_resistive"] = b[12]   # 0 离位 / 1 在位
    if len(b) >= 14:
        a["hr_gain"] = b[13]
    if len(b) >= 15:
        a["resp_gain"] = b[14]
    if len(b) >= 16:
        t = b[15]
        a["temperature"] = -(t & 0x7F) if t & 0x80 else t   # 加速度温度 ℃
    if len(b) >= 17:
        a["bp_diastolic"] = b[16]      # 255 = 未计算出
    if len(b) >= 18:
        a["bp_systolic"] = b[17]       # 255 = 未计算出
    if len(b) >= 19:
        a["placement"] = b[18]         # 0 正放 / 1 反放 / 2 侧倒 / 3 未知
    if len(b) >= 20:
        a["resp_state"] = b[19]        # 0 未知 / 1 呼吸 / 2 呼吸暂停
    return a
