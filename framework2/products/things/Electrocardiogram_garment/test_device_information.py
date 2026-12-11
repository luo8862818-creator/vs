#!/usr/bin/env python3
"""
心电衣设备信息解析工具 - 最终修正版
电量采集周期单位：秒
"""

import asyncio
import time
import struct
import binascii
from bleak import BleakClient, BleakError
from typing import Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum

# 设备配置
DEVICE_MAC = "D7:D8:00:C1:01:00"
SERVICE_UUID = "07830001-8535-b5a0-7140-a304d2495cb7"
CHARACTERISTIC_UUID = "07830003-8535-b5a0-7140-a304d2495cb7"

# 期望的数据特征
EXPECTED_HEADER = "FF"  # 数据类型: 设备信息
EXPECTED_DEVICE_TYPE = "02"  # 设备型号: 心电衣
EXPECTED_LENGTH = 21  # 总长度: 21字节

class Mode(IntEnum):
    """工作模式枚举"""
    HEART_RATE = 0x00
    ECG = 0x01

class Gain(IntEnum):
    """ECG增益档位枚举"""
    GAIN_1 = 1
    GAIN_2 = 2
    GAIN_3 = 3
    GAIN_4 = 4
    GAIN_5 = 5
    GAIN_6 = 6
    GAIN_7 = 7
    GAIN_8 = 8

class HeartRateSamplingMode(IntEnum):
    """心率采样模式枚举"""
    CONTINUOUS = 0x00
    INTERVAL = 0x01

@dataclass
class DeviceInfo:
    """设备信息数据结构"""
    # 基本头信息
    data_type: int          # 数据类型 (1字节) 0xFF = 设备信息
    data_length: int        # 后续数据长度 (1字节)
    device_model: int       # 设备型号 (1字节) 0x02 = 心电衣
    
    # 设备信息字段
    mode: Mode              # 模式 (1字节)
    gain: Gain              # 增益 (1字节)
    hr_sample_rate: int     # 心率采样率 (2字节) - 字节5-6: 0x0020 = 32Hz
    ecg_sample_rate: int    # ECG采样率 (2字节) - 字节7-8: 0x0100 = 256Hz
    temp_humidity_interval: int  # 温湿度采集周期 (2字节) - 字节9-10: 0x012C = 300秒
    acc_sample_rate: int    # 加速度采样率 (2字节) - 字节11-12: 0x000A = 10Hz
    battery_interval: int   # 电量采集周期 (2字节) - 字节13-14: 0x012C = 300秒
    
    # 心率采样配置信息 (6字节)
    hr_sampling_mode: HeartRateSamplingMode  # 心率采样模式 (1字节)
    hr_sampling_time: int   # 心率采样时间 (1字节)
    hr_sampling_interval: int  # 心率采样周期 (1字节)
    hr_max_collect_time: int  # 心率最大采集时间 (1字节)
    hr_confidence_interval: int  # 心率采集置信区间 (1字节)
    hr_continuous_count: int  # 需要连续采集合法心率个数 (1字节)
    
    # 原始数据
    raw_data: bytes
    hex_string: str
    timestamp: str

class ECGDeviceInfoParserFinal:
    """心电衣设备信息解析器 - 最终版"""
    
    def __init__(self):
        self.device_info_received = False
        self.device_info: Optional[DeviceInfo] = None
        self.connection_attempts = 0
        self.max_retries = 5
        self.retry_delay = 2
        self.client: Optional[BleakClient] = None
        self.is_listening = False
    
    def parse_two_byte_big_endian(self, data: bytes, start_idx: int) -> int:
        """解析大端序的2字节数据"""
        return struct.unpack('>H', data[start_idx:start_idx+2])[0]
    
    def hex_to_decimal(self, hex_str: str) -> int:
        """十六进制字符串转十进制"""
        return int(hex_str, 16)
    
    def validate_and_parse_data(self, data: bytes) -> Optional[DeviceInfo]:
        """验证并解析21字节设备信息数据"""
        if len(data) != EXPECTED_LENGTH:
            print(f"❌ 数据长度错误: 期望{EXPECTED_LENGTH}字节, 实际{len(data)}字节")
            return None
        
        hex_str = binascii.hexlify(data).upper().decode()
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        print(f"\n📊 原始数据: {hex_str}")
        print(f"📏 数据长度: {len(data)}字节")
        
        # 验证包头
        if hex_str[:2] != EXPECTED_HEADER:
            print(f"❌ 数据类型错误: 期望0x{EXPECTED_HEADER}, 实际0x{hex_str[:2]}")
            return None
        
        if hex_str[4:6] != EXPECTED_DEVICE_TYPE:
            print(f"❌ 设备型号错误: 期望0x{EXPECTED_DEVICE_TYPE}, 实际0x{hex_str[4:6]}")
            return None
        
        try:
            # 解析基本头信息
            data_type = data[0]
            data_length = data[1]
            device_model = data[2]
            
            print(f"\n🔍 基本头信息:")
            print(f"  字节[0]: 0x{hex_str[0:2]} = {data_type} ({'设备信息' if data_type == 0xFF else '其他'})")
            print(f"  字节[1]: 0x{hex_str[2:4]} = {data_length} (数据长度: {data_length}字节)")
            print(f"  字节[2]: 0x{hex_str[4:6]} = {device_model} ({'心电衣' if device_model == 0x02 else '其他'})")
            
            # 解析设备信息字段
            mode_byte = data[3]
            gain_byte = data[4]
            
            print(f"\n🔍 设备信息字段:")
            print(f"  字节[3]: 0x{hex_str[6:8]} = {mode_byte} ({'心率模式' if mode_byte == 0x00 else 'ECG模式' if mode_byte == 0x01 else '未知'})")
            print(f"  字节[4]: 0x{hex_str[8:10]} = {gain_byte} (ECG增益: 档位{gain_byte})")
            
            # 解析2字节字段 - 大端序
            print(f"\n🔍 采样率与周期字段 (大端序):")
            
            # 字节5-6: 心率采样率 (大端序: 0x0020 = 32)
            hr_sample_rate = self.parse_two_byte_big_endian(data, 5)
            hr_hex = hex_str[10:14]
            print(f"  字节[5-6]: 0x{hr_hex} = {hr_sample_rate} Hz")
            
            # 字节7-8: ECG采样率 (大端序: 0x0100 = 256)
            ecg_sample_rate = self.parse_two_byte_big_endian(data, 7)
            ecg_hex = hex_str[14:18]
            print(f"  字节[7-8]: 0x{ecg_hex} = {ecg_sample_rate} Hz")
            
            # 字节9-10: 温湿度采集周期 (大端序: 0x012C = 300)
            temp_humidity_interval = self.parse_two_byte_big_endian(data, 9)
            temp_hex = hex_str[18:22]
            print(f"  字节[9-10]: 0x{temp_hex} = {temp_humidity_interval} 秒")
            
            # 字节11-12: 加速度采样率 (大端序: 0x000A = 10)
            acc_sample_rate = self.parse_two_byte_big_endian(data, 11)
            acc_hex = hex_str[22:26]
            print(f"  字节[11-12]: 0x{acc_hex} = {acc_sample_rate} Hz")
            
            # 字节13-14: 电量采集周期 (大端序: 0x012C = 300) - 单位: 秒
            battery_interval = self.parse_two_byte_big_endian(data, 13)
            battery_hex = hex_str[26:30]
            print(f"  字节[13-14]: 0x{battery_hex} = {battery_interval} 秒")
            
            # 解析心率采样配置信息
            print(f"\n🔍 心率采样配置信息:")
            hr_sampling_mode_byte = data[15]
            hr_sampling_time = data[16]
            hr_sampling_interval = data[17]
            hr_max_collect_time = data[18]
            hr_confidence_interval = data[19]
            hr_continuous_count = data[20]
            
            print(f"  字节[15]: 0x{hex_str[30:32]} = {hr_sampling_mode_byte} (心率采样模式)")
            print(f"  字节[16]: 0x{hex_str[32:34]} = {hr_sampling_time} (心率采样时间)")
            print(f"  字节[17]: 0x{hex_str[34:36]} = {hr_sampling_interval} (心率采样周期)")
            print(f"  字节[18]: 0x{hex_str[36:38]} = {hr_max_collect_time} (最大采集时间)")
            print(f"  字节[19]: 0x{hex_str[38:40]} = {hr_confidence_interval} (采集置信区间)")
            print(f"  字节[20]: 0x{hex_str[40:42]} = {hr_continuous_count} (连续合法心率数)")
            
            # 创建设备信息对象
            device_info = DeviceInfo(
                data_type=data_type,
                data_length=data_length,
                device_model=device_model,
                mode=Mode(mode_byte) if mode_byte in [0x00, 0x01] else mode_byte,
                gain=Gain(gain_byte) if 1 <= gain_byte <= 8 else gain_byte,
                hr_sample_rate=hr_sample_rate,
                ecg_sample_rate=ecg_sample_rate,
                temp_humidity_interval=temp_humidity_interval,
                acc_sample_rate=acc_sample_rate,
                battery_interval=battery_interval,
                hr_sampling_mode=HeartRateSamplingMode(hr_sampling_mode_byte) if hr_sampling_mode_byte in [0x00, 0x01] else hr_sampling_mode_byte,
                hr_sampling_time=hr_sampling_time,
                hr_sampling_interval=hr_sampling_interval,
                hr_max_collect_time=hr_max_collect_time,
                hr_confidence_interval=hr_confidence_interval,
                hr_continuous_count=hr_continuous_count,
                raw_data=data,
                hex_string=hex_str,
                timestamp=timestamp
            )
            
            print(f"\n✅ 数据解析完成")
            return device_info
            
        except Exception as e:
            print(f"❌ 数据解析错误: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def format_time_interval(self, seconds: int) -> str:
        """格式化时间间隔为易读格式"""
        if seconds < 60:
            return f"{seconds}秒"
        elif seconds < 3600:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            if remaining_seconds == 0:
                return f"{minutes}分钟"
            else:
                return f"{minutes}分钟{remaining_seconds}秒"
        else:
            hours = seconds // 3600
            remaining_seconds = seconds % 3600
            minutes = remaining_seconds // 60
            if minutes == 0:
                return f"{hours}小时"
            else:
                return f"{hours}小时{minutes}分钟"
    
    def print_device_info_summary(self, device_info: DeviceInfo):
        """打印设备信息摘要"""
        print("\n" + "="*80)
        print("心电衣设备信息解析结果")
        print("="*80)
        
        print(f"接收时间: {device_info.timestamp}")
        print(f"原始数据: {device_info.hex_string}")
        print()
        
        print("📋 设备配置摘要:")
        print(f"  ├── 工作模式: {'心率模式' if device_info.mode == Mode.HEART_RATE else 'ECG模式' if device_info.mode == Mode.ECG else f'未知({device_info.mode})'}")
        print(f"  ├── ECG增益: {'档位' + str(device_info.gain.value) if isinstance(device_info.gain, Gain) else f'值{device_info.gain}'}")
        print(f"  ├── 心率采样率: {device_info.hr_sample_rate} Hz")
        print(f"  ├── ECG采样率: {device_info.ecg_sample_rate} Hz")
        print(f"  ├── 温湿度周期: {device_info.temp_humidity_interval} 秒 ({self.format_time_interval(device_info.temp_humidity_interval)})")
        print(f"  ├── 加速度采样: {'关闭' if device_info.acc_sample_rate == 0 else f'{device_info.acc_sample_rate} Hz'}")
        print(f"  └── 电量采集周期: {device_info.battery_interval} 秒 ({self.format_time_interval(device_info.battery_interval)})")
        
        print(f"\n📊 心率采样配置:")
        hr_mode_str = "连续采样" if device_info.hr_sampling_mode == HeartRateSamplingMode.CONTINUOUS else \
                     "间隔采样" if device_info.hr_sampling_mode == HeartRateSamplingMode.INTERVAL else \
                     f"未知模式({device_info.hr_sampling_mode})"
        print(f"  ├── 采样模式: {hr_mode_str}")
        print(f"  ├── 采样时间: {device_info.hr_sampling_time}")
        print(f"  ├── 采样周期: {device_info.hr_sampling_interval}")
        print(f"  ├── 最大采集时间: {device_info.hr_max_collect_time}")
        print(f"  ├── 置信区间: {device_info.hr_confidence_interval}")
        print(f"  └── 连续合法心率: {device_info.hr_continuous_count} 个")
        
        print("\n" + "="*80)
    
    def print_detailed_hex_analysis(self, hex_str: str):
        """打印详细的十六进制分析"""
        print("\n" + "="*80)
        print("十六进制详细分析")
        print("="*80)
        
        print("字节位置 | 十六进制 | 十进制 | 解析说明")
        print("--------|----------|--------|----------")
        
        # 基本头信息
        byte0 = hex_str[0:2]
        dec0 = self.hex_to_decimal(byte0)
        print(f"字节[0] | {byte0}       | {dec0:3d}   | 数据类型: {'0xFF(设备信息)' if byte0 == 'FF' else '其他'}")
        
        byte1 = hex_str[2:4]
        dec1 = self.hex_to_decimal(byte1)
        print(f"字节[1] | {byte1}       | {dec1:3d}   | 数据长度: {dec1}字节")
        
        byte2 = hex_str[4:6]
        dec2 = self.hex_to_decimal(byte2)
        print(f"字节[2] | {byte2}       | {dec2:3d}   | 设备型号: {'0x02(心电衣)' if byte2 == '02' else '其他'}")
        
        # 设备信息字段
        byte3 = hex_str[6:8]
        dec3 = self.hex_to_decimal(byte3)
        mode_str = "心率模式" if dec3 == 0 else "ECG模式" if dec3 == 1 else "未知"
        print(f"字节[3] | {byte3}       | {dec3:3d}   | 工作模式: {dec3} ({mode_str})")
        
        byte4 = hex_str[8:10]
        dec4 = self.hex_to_decimal(byte4)
        print(f"字节[4] | {byte4}      | {dec4:3d}   | ECG增益: {dec4} ({'有效' if 1 <= dec4 <= 8 else '无效'})")
        
        # 2字节字段 (大端序)
        hr_bytes = hex_str[10:14]  # 0020
        hr_dec = self.hex_to_decimal(hr_bytes)
        print(f"字节[5-6] | {hr_bytes}    | {hr_dec:5d} | 心率采样率: {hr_dec}Hz")
        
        ecg_bytes = hex_str[14:18]  # 0100
        ecg_dec = self.hex_to_decimal(ecg_bytes)
        print(f"字节[7-8] | {ecg_bytes}    | {ecg_dec:5d} | ECG采样率: {ecg_dec}Hz")
        
        temp_bytes = hex_str[18:22]  # 012C
        temp_dec = self.hex_to_decimal(temp_bytes)
        temp_readable = self.format_time_interval(temp_dec)
        print(f"字节[9-10]| {temp_bytes}    | {temp_dec:5d} | 温湿度周期: {temp_dec}秒 ({temp_readable})")
        
        acc_bytes = hex_str[22:26]  # 000A
        acc_dec = self.hex_to_decimal(acc_bytes)
        print(f"字节[11-12]| {acc_bytes}    | {acc_dec:5d} | 加速度采样率: {acc_dec}Hz")
        
        battery_bytes = hex_str[26:30]  # 012C
        battery_dec = self.hex_to_decimal(battery_bytes)
        battery_readable = self.format_time_interval(battery_dec)
        print(f"字节[13-14]| {battery_bytes}    | {battery_dec:5d} | 电量采集周期: {battery_dec}秒 ({battery_readable})")
        
        # 心率采样配置
        byte15 = hex_str[30:32]
        dec15 = self.hex_to_decimal(byte15)
        print(f"字节[15] | {byte15}       | {dec15:3d}   | 心率采样模式: {dec15}")
        
        byte16 = hex_str[32:34]
        dec16 = self.hex_to_decimal(byte16)
        print(f"字节[16] | {byte16}       | {dec16:3d}   | 采样时间: {dec16}")
        
        byte17 = hex_str[34:36]
        dec17 = self.hex_to_decimal(byte17)
        print(f"字节[17] | {byte17}       | {dec17:3d}   | 采样周期: {dec17}")
        
        byte18 = hex_str[36:38]
        dec18 = self.hex_to_decimal(byte18)
        print(f"字节[18] | {byte18}       | {dec18:3d}   | 最大采集时间: {dec18}")
        
        byte19 = hex_str[38:40]
        dec19 = self.hex_to_decimal(byte19)
        print(f"字节[19] | {byte19}       | {dec19:3d}   | 置信区间: {dec19}")
        
        byte20 = hex_str[40:42]
        dec20 = self.hex_to_decimal(byte20)
        print(f"字节[20] | {byte20}       | {dec20:3d}   | 连续合法心率数: {dec20}")
        
        print("="*80)
        
        # 显示重要说明
        print("\n📝 重要说明:")
        print(f"  1. 所有2字节字段使用大端序(Big Endian)")
        print(f"  2. 心率采样率: 0x{hr_bytes} = {hr_dec} Hz")
        print(f"  3. ECG采样率: 0x{ecg_bytes} = {ecg_dec} Hz")
        print(f"  4. 温湿度采集周期: 0x{temp_bytes} = {temp_dec} 秒 ({temp_readable})")
        print(f"  5. 加速度采样率: 0x{acc_bytes} = {acc_dec} Hz")
        print(f"  6. 电量采集周期: 0x{battery_bytes} = {battery_dec} 秒 ({battery_readable}) ⚠ 单位是秒")
    
    def data_handler(self, sender, data):
        """BLE数据接收处理函数"""
        if not self.is_listening:
            return
        
        print(f"\n" + "="*60)
        print(f"📡 [收到数据] 长度: {len(data)}字节")
        
        # 解析设备信息
        device_info = self.validate_and_parse_data(data)
        
        if device_info:
            self.device_info = device_info
            self.device_info_received = True
            
            # 显示摘要
            self.print_device_info_summary(device_info)
            
            # 显示详细的十六进制分析
            self.print_detailed_hex_analysis(device_info.hex_string)
            
            return True
        else:
            hex_str = binascii.hexlify(data).upper().decode()
            print(f"❌ 无法解析数据: {hex_str}")
            return False
    
    async def connect_with_retry(self) -> bool:
        """带重试的连接"""
        for attempt in range(1, self.max_retries + 1):
            self.connection_attempts = attempt
            
            print(f"\n🔗 连接尝试 {attempt}/{self.max_retries}...")
            
            try:
                self.client = BleakClient(DEVICE_MAC, timeout=10)
                await self.client.connect()
                print("✅ 连接成功")
                return True
                    
            except Exception as e:
                print(f"❌ 连接失败: {e}")
                
                if attempt < self.max_retries:
                    print(f"⏳ 等待 {self.retry_delay}秒后重试...")
                    await asyncio.sleep(self.retry_delay)
        
        print(f"\n❌ 连接失败: 经过 {self.max_retries} 次尝试仍无法连接")
        return False
    
    async def start_listening(self) -> bool:
        """开始侦听设备信息"""
        if not self.client or not self.client.is_connected:
            print("❌ 设备未连接")
            return False
        
        try:
            print("\n🔔 启用数据通知...")
            
            # 启用通知
            await self.client.start_notify(CHARACTERISTIC_UUID, self.data_handler)
            self.is_listening = True
            print("✅ 侦听已启用")
            print("⚠ 重要: 测试结束后会自动关闭侦听，避免影响下次连接")
            return True
                
        except Exception as e:
            print(f"❌ 启用通知失败: {e}")
            return False
    
    async def stop_listening(self):
        """停止侦听设备信息"""
        if not self.client or not self.client.is_connected:
            return
        
        try:
            if self.is_listening:
                print("\n🔕 正在关闭侦听...")
                await self.client.stop_notify(CHARACTERISTIC_UUID)
                self.is_listening = False
                print("✅ 侦听已关闭")
        except Exception as e:
            print(f"❌ 关闭侦听失败: {e}")
    
    async def disconnect_device(self):
        """断开设备连接"""
        if self.client and self.client.is_connected:
            print("\n🔌 正在断开设备连接...")
            try:
                await self.client.disconnect()
                print("✅ 设备已断开")
            except Exception as e:
                print(f"❌ 断开连接失败: {e}")
    
    async def wait_for_device_info(self, timeout: int) -> bool:
        """等待设备信息"""
        print(f"\n⏱️ 等待设备信息，超时: {timeout}秒")
        print("期待21字节设备信息数据...")
        print("按 Ctrl+C 可提前结束")
        
        start_time = time.time()
        
        try:
            while time.time() - start_time < timeout:
                if self.device_info_received:
                    return True
                
                elapsed = time.time() - start_time
                remaining = timeout - elapsed
                print(f"\r⏳ 等待中... {elapsed:.1f}s / {timeout}s", end="", flush=True)
                await asyncio.sleep(0.1)
            
            print(f"\n\n⏰ 监听超时")
            return False
            
        except KeyboardInterrupt:
            print("\n\n🛑 用户中断")
            return self.device_info_received
    
    async def run_test(self, timeout: int = 30) -> bool:
        """运行测试"""
        print("="*80)
        print("心电衣设备信息解析工具 - 最终版")
        print("="*80)
        print("特点:")
        print("  1. 大端序解析 (十六进制直接转十进制)")
        print("  2. 电量采集周期单位: 秒 ⚠ 重要修正")
        print("  3. 自动关闭侦听，避免影响下次连接")
        print("="*80)
        
        test_result = False
        
        try:
            # 连接设备
            if not await self.connect_with_retry():
                return False
            
            # 开始侦听
            if not await self.start_listening():
                return False
            
            # 等待设备信息
            test_result = await self.wait_for_device_info(timeout)
            
            return test_result
            
        except Exception as e:
            print(f"❌ 测试过程中出错: {e}")
            return False
            
        finally:
            # 确保在测试结束后关闭侦听和断开连接
            print("\n" + "="*50)
            print("测试结束，开始清理...")
            print("="*50)
            
            # 1. 先停止侦听
            await self.stop_listening()
            
            # 2. 再断开设备连接
            await self.disconnect_device()
            
            print("✅ 清理完成，可以安全进行下次测试")

async def main():
    """主函数"""
    print("心电衣设备信息解析工具")
    print("版本: 6.0 (电量周期单位修正版)")
    print()
    
    # 显示设备信息文档摘要
    print("数据格式说明 (修正):")
    print("  字节0: 数据类型 (0xFF=设备信息)")
    print("  字节1: 数据长度")
    print("  字节2: 设备型号 (0x02=心电衣)")
    print("  字节3: 工作模式 (0x00=心率, 0x01=ECG)")
    print("  字节4: ECG增益 (1-8)")
    print("  字节5-6: 心率采样率 (Hz, 大端序)")
    print("  字节7-8: ECG采样率 (Hz, 大端序)")
    print("  字节9-10: 温湿度采集周期 (秒, 大端序)")
    print("  字节11-12: 加速度采样率 (Hz, 大端序)")
    print("  字节13-14: 电量采集周期 (秒, 大端序) ⚠ 修正: 单位是秒")
    print("  字节15-20: 心率采样配置信息")
    print()
    
    # 获取参数
    try:
        timeout_input = input("测试时长(秒, 默认30): ").strip()
        test_timeout = int(timeout_input) if timeout_input else 30
    except:
        test_timeout = 30
    
    # 创建解析器并运行测试
    parser = ECGDeviceInfoParserFinal()
    
    try:
        success = await parser.run_test(test_timeout)
        
        print("\n" + "="*80)
        if success:
            print("🎉 测试成功!")
            print("✅ 成功解析心电衣设备信息")
            if parser.device_info:
                print(f"📊 电量采集周期: {parser.device_info.battery_interval} 秒")
                print(f"   易读格式: {parser.format_time_interval(parser.device_info.battery_interval)}")
        else:
            print("❌ 测试失败")
            if not parser.device_info_received:
                print("未收到有效的设备信息数据")
        print("="*80)
        
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n程序运行错误: {e}")

if __name__ == "__main__":
    # Windows兼容性设置
    import sys
    import platform
    
    if sys.version_info >= (3, 8) and platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # 运行主程序
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n程序已退出")
    
    input("\n按Enter键退出...")