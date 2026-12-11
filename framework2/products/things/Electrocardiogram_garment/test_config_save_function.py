#!/usr/bin/env python3
"""
心电衣配置信息保存功能测试工具
测试步骤：
1. 连接设备并打开侦听（按照配置重试）
2. 依次发送配置指令（从config.yaml读取）
3. 发送完成后先关闭侦听，再打开侦听
4. 查看收到的设备信息中配置是否和设置一致
"""

import asyncio
import time
import struct
import binascii
import yaml
from bleak import BleakClient, BleakScanner
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum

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
    hr_sample_rate: int     # 心率采样率 (2字节) 
    ecg_sample_rate: int    # ECG采样率 (2字节) 
    temp_humidity_interval: int  # 温湿度采集周期 (2字节)
    acc_sample_rate: int    # 加速度采样率 (2字节)
    battery_interval: int   # 电量采集周期 (2字节)
    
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

@dataclass
class TestConfig:
    """测试配置指令"""
    name: str
    command_hex: str
    command_bytes: bytes
    expected_values: Dict[str, int]  # 期望值字典，支持多个字段验证
    description: str

@dataclass 
class TestResult:
    """测试结果"""
    config_name: str
    expected_values: Dict[str, int]
    actual_values: Dict[str, int]
    passed: bool
    description: str

class ECGConfigSaveTester:
    """心电衣配置保存功能测试器"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.device_info: Optional[DeviceInfo] = None
        self.client: Optional[BleakClient] = None
        self.is_listening = False
        self.device_info_received = False
        self.test_configs: List[TestConfig] = []
        self.test_results: List[TestResult] = []
        self.config_data: Dict[str, Any] = {}
        
        # 加载配置文件
        self.load_config()
        
        # 初始化测试配置
        self.init_test_configs()
        
        # 从配置中获取设备信息
        self.device_config = self.config_data['device']
        self.commands_config = self.config_data['commands']
        self.test_config = self.config_data['test']
        self.runtime_config = self.config_data['runtime']
        
    def load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = yaml.safe_load(f)
            
            print(f"✅ 配置文件 {self.config_path} 加载成功")
            
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            raise
    
    def init_test_configs(self):
        """从配置文件初始化测试配置指令"""
        try:
            config_save_tests = self.config_data['commands']['config_save_tests']
            
            # 心率/ECG采样率设置
            hr_ecg_config = config_save_tests['hr_ecg_sample_rate']
            self.test_configs.append(TestConfig(
                name="心率/ECG采样率设置",
                command_hex=hr_ecg_config['command'],
                command_bytes=bytes.fromhex(hr_ecg_config['command']),
                expected_values=hr_ecg_config['expected_values'],
                description=hr_ecg_config['description']
            ))
            
            # ECG增益设置
            gain_config = config_save_tests['ecg_gain']
            self.test_configs.append(TestConfig(
                name="ECG增益设置",
                command_hex=gain_config['command'],
                command_bytes=bytes.fromhex(gain_config['command']),
                expected_values=gain_config['expected_values'],
                description=gain_config['description']
            ))
            
            # 电量采集周期设置
            battery_config = config_save_tests['battery_interval']
            self.test_configs.append(TestConfig(
                name="电量采集周期设置",
                command_hex=battery_config['command'],
                command_bytes=bytes.fromhex(battery_config['command']),
                expected_values=battery_config['expected_values'],
                description=battery_config['description']
            ))
            
            # 温湿度采集周期设置
            temp_config = config_save_tests['temp_humidity_interval']
            # 获取指令引用
            command_ref = temp_config.get('command_ref')
            if command_ref:
                # 从引用获取实际指令
                command_hex = self.config_data['commands'][command_ref]
            else:
                command_hex = temp_config['command']
                
            self.test_configs.append(TestConfig(
                name="温湿度采集周期设置",
                command_hex=command_hex,
                command_bytes=bytes.fromhex(command_hex),
                expected_values=temp_config['expected_values'],
                description=temp_config['description']
            ))
            
            print(f"✅ 已加载 {len(self.test_configs)} 个测试配置")
            
        except KeyError as e:
            print(f"❌ 配置文件中缺少必要的键: {e}")
            raise
    
    def parse_two_byte_big_endian(self, data: bytes, start_idx: int) -> int:
        """解析大端序的2字节数据"""
        return struct.unpack('>H', data[start_idx:start_idx+2])[0]
    
    def parse_device_info(self, data: bytes) -> Optional[DeviceInfo]:
        """解析设备信息数据"""
        # 从配置中获取设备信息格式
        device_info_format = self.config_data['data_formats']['device_info']
        expected_length = device_info_format['total_bytes']
        
        if len(data) != expected_length:
            print(f"❌ 数据长度错误: 期望{expected_length}字节, 实际{len(data)}字节")
            return None
        
        hex_str = binascii.hexlify(data).upper().decode()
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # 验证包头
        if data[0] != device_info_format['data_type']:
            print(f"❌ 数据类型错误: 期望0x{device_info_format['data_type']:02x}, 实际0x{data[0]:02x}")
            return None
        
        try:
            # 解析基本头信息
            data_type = data[0]
            data_length = data[device_info_format['length_offset']]
            device_model = data[device_info_format['device_model_offset']]
            
            # 解析设备信息字段
            mode_byte = data[device_info_format['mode_offset']]
            gain_byte = data[device_info_format['gain_offset']]
            
            # 解析2字节字段 - 大端序
            hr_sample_rate = self.parse_two_byte_big_endian(
                data, device_info_format['hr_sample_rate_offset']
            )
            ecg_sample_rate = self.parse_two_byte_big_endian(
                data, device_info_format['ecg_sample_rate_offset']
            )
            temp_humidity_interval = self.parse_two_byte_big_endian(
                data, device_info_format['temp_humidity_interval_offset']
            )
            acc_sample_rate = self.parse_two_byte_big_endian(
                data, device_info_format['acc_sample_rate_offset']
            )
            battery_interval = self.parse_two_byte_big_endian(
                data, device_info_format['battery_interval_offset']
            )
            
            # 解析心率采样配置信息
            hr_config_start = device_info_format['hr_sampling_config_offset']
            hr_sampling_mode_byte = data[hr_config_start]
            hr_sampling_time = data[hr_config_start + 1]
            hr_sampling_interval = data[hr_config_start + 2]
            hr_max_collect_time = data[hr_config_start + 3]
            hr_confidence_interval = data[hr_config_start + 4]
            hr_continuous_count = data[hr_config_start + 5]
            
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
            
            return device_info
            
        except Exception as e:
            print(f"❌ 数据解析错误: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def data_handler(self, sender, data):
        """BLE数据接收处理函数"""
        if not self.is_listening:
            return
        
        # 检查是否是设备信息数据
        device_info_format = self.config_data['data_formats']['device_info']
        if len(data) == device_info_format['total_bytes'] and data[0] == device_info_format['data_type']:
            print(f"\n📡 [收到设备信息] 长度: {len(data)}字节")
            
            # 解析设备信息
            device_info = self.parse_device_info(data)
            
            if device_info:
                self.device_info = device_info
                self.device_info_received = True
                
                # 显示设备信息
                self.display_device_info(device_info)
    
    def display_device_info(self, device_info: DeviceInfo):
        """显示设备信息"""
        print("\n" + "="*80)
        print("📋 设备信息解析结果")
        print("="*80)
        
        print(f"接收时间: {device_info.timestamp}")
        print(f"原始数据: {device_info.hex_string}")
        print()
        
        print("设备配置信息:")
        print(f"  ├── 工作模式: {'心率模式' if device_info.mode == Mode.HEART_RATE else 'ECG模式' if device_info.mode == Mode.ECG else f'未知({device_info.mode})'}")
        print(f"  ├── ECG增益: {'档位' + str(device_info.gain.value) if isinstance(device_info.gain, Gain) else f'值{device_info.gain}'}")
        print(f"  ├── 心率采样率: {device_info.hr_sample_rate} Hz")
        print(f"  ├── ECG采样率: {device_info.ecg_sample_rate} Hz")
        print(f"  ├── 温湿度周期: {device_info.temp_humidity_interval} 秒")
        print(f"  ├── 加速度采样: {'关闭' if device_info.acc_sample_rate == 0 else f'{device_info.acc_sample_rate} Hz'}")
        print(f"  └── 电量采集周期: {device_info.battery_interval} 秒")
        
        print("="*80)
    
    async def connect_with_retry(self) -> bool:
        """带重试的连接设备"""
        mac_address = self.device_config['mac_address'].upper()
        timeout = self.runtime_config['timeout']
        max_reconnect = self.runtime_config['max_reconnect']
        
        print(f"\n🔗 尝试连接设备 {mac_address}")
        print(f"   连接超时: {timeout}秒")
        print(f"   最大重试次数: {max_reconnect}")
        
        for attempt in range(1, max_reconnect + 1):
            print(f"\n尝试 {attempt}/{max_reconnect}...")
            
            try:
                # 首先扫描设备
                print(f"正在扫描设备 {mac_address}...")
                device = await BleakScanner.find_device_by_address(
                    mac_address,
                    timeout=timeout
                )
                
                if device is None:
                    print(f"❌ 未找到设备 {mac_address}")
                    if attempt < max_reconnect:
                        print(f"⏳ 等待2秒后重试...")
                        await asyncio.sleep(2)
                    continue
                
                print(f"✅ 找到设备，正在连接...")
                
                # 连接设备
                self.client = BleakClient(device)
                await self.client.connect(timeout=timeout)
                print("✅ 连接成功")
                return True
                
            except asyncio.TimeoutError:
                print(f"❌ 连接超时")
                if attempt < max_reconnect:
                    print(f"⏳ 等待2秒后重试...")
                    await asyncio.sleep(2)
                    
            except Exception as e:
                print(f"❌ 连接失败: {e}")
                if attempt < max_reconnect:
                    print(f"⏳ 等待2秒后重试...")
                    await asyncio.sleep(2)
        
        print(f"\n❌ 经过 {max_reconnect} 次尝试仍无法连接到设备")
        return False
    
    async def setup_notifications(self) -> bool:
        """设置通知"""
        try:
            notify_char_uuid = self.device_config['notify_char_uuid']
            print(f"\n🔔 启用数据通知... (UUID: {notify_char_uuid})")
            
            # 启用通知
            await self.client.start_notify(notify_char_uuid, self.data_handler)
            self.is_listening = True
            print("✅ 侦听已启用")
            return True
                
        except Exception as e:
            print(f"❌ 启用通知失败: {e}")
            return False
    
    async def stop_notifications(self):
        """停止通知"""
        try:
            if self.is_listening:
                print("\n🔕 正在关闭侦听...")
                notify_char_uuid = self.device_config['notify_char_uuid']
                await self.client.stop_notify(notify_char_uuid)
                self.is_listening = False
                print("✅ 侦听已关闭")
        except Exception as e:
            print(f"❌ 关闭侦听失败: {e}")
    
    async def send_command(self, command: bytes, description: str) -> bool:
        """发送指令到设备"""
        try:
            write_char_uuid = self.device_config['write_char_uuid']
            print(f"\n📤 发送指令: {description}")
            print(f"   指令内容: {command.hex()}")
            print(f"   目标特征: {write_char_uuid}")
            
            await self.client.write_gatt_char(
                write_char_uuid,
                command,
                response=True
            )
            
            print("✅ 指令发送成功")
            return True
            
        except Exception as e:
            print(f"❌ 发送指令失败: {e}")
            return False
    
    async def wait_for_device_info(self, timeout: int = None) -> bool:
        """等待设备信息"""
        if timeout is None:
            timeout = self.test_config['config_save']['listen_timeout']
            
        print(f"\n⏱️ 等待设备信息，超时: {timeout}秒...")
        
        start_time = time.time()
        
        try:
            while time.time() - start_time < timeout:
                if self.device_info_received:
                    return True
                
                elapsed = time.time() - start_time
                remaining = timeout - elapsed
                print(f"\r⏳ 等待中... {elapsed:.1f}s / {timeout}s", end="", flush=True)
                await asyncio.sleep(0.1)
            
            print(f"\n⏰ 等待超时，未收到设备信息")
            return False
            
        except KeyboardInterrupt:
            print("\n\n🛑 用户中断等待")
            return self.device_info_received
    
    def get_field_values(self, device_info: DeviceInfo) -> Dict[str, int]:
        """获取设备信息所有字段值"""
        return {
            'hr_sample_rate': device_info.hr_sample_rate,
            'ecg_sample_rate': device_info.ecg_sample_rate,
            'gain': device_info.gain.value if isinstance(device_info.gain, Gain) else device_info.gain,
            'temp_humidity_interval': device_info.temp_humidity_interval,
            'battery_interval': device_info.battery_interval,
            'acc_sample_rate': device_info.acc_sample_rate,
            'mode': device_info.mode.value if isinstance(device_info.mode, Mode) else device_info.mode,
        }
    
    def verify_config_save(self) -> List[TestResult]:
        """验证配置保存结果"""
        if not self.device_info:
            print("❌ 没有可用的设备信息进行验证")
            return []
        
        print("\n" + "="*80)
        print("🔍 开始验证配置保存结果")
        print("="*80)
        
        results = []
        all_actual_values = self.get_field_values(self.device_info)
        
        for test_config in self.test_configs:
            # 验证每个期望值
            all_passed = True
            actual_values = {}
            
            for field, expected_value in test_config.expected_values.items():
                actual_value = all_actual_values.get(field)
                
                if actual_value is None:
                    print(f"❌ 无法获取字段 {field} 的值")
                    all_passed = False
                    continue
                
                actual_values[field] = actual_value
                
                # 检查是否匹配
                passed = (actual_value == expected_value)
                if not passed:
                    all_passed = False
            
            # 创建测试结果
            result = TestResult(
                config_name=test_config.name,
                expected_values=test_config.expected_values,
                actual_values=actual_values,
                passed=all_passed,
                description=test_config.description
            )
            
            results.append(result)
            
            # 显示结果
            status = "✅ 通过" if all_passed else "❌ 失败"
            print(f"{status} {test_config.name}")
            for field, expected_value in test_config.expected_values.items():
                actual_value = actual_values.get(field, "N/A")
                field_status = "✓" if actual_value == expected_value else "✗"
                print(f"   {field_status} {field}: 期望={expected_value}, 实际={actual_value}")
            print(f"   描述: {test_config.description}")
            print()
        
        return results
    
    async def run_test(self) -> bool:
        """运行配置保存功能测试"""
        print("="*80)
        print("心电衣配置信息保存功能测试")
        print("="*80)
        print("测试步骤:")
        print("  1. 连接设备并打开侦听（按照配置重试）")
        print("  2. 依次发送配置指令（从config.yaml读取）")
        print("  3. 关闭侦听后再打开侦听")
        print("  4. 验证设备信息中的配置是否与设置一致")
        print("="*80)
        
        # 显示测试配置信息
        print("\n📋 测试配置信息:")
        for i, test_config in enumerate(self.test_configs, 1):
            print(f"  {i}. {test_config.name}")
            print(f"     指令: {test_config.command_hex}")
            print(f"     描述: {test_config.description}")
            print(f"     期望值: {test_config.expected_values}")
        
        print("="*80)
        
        try:
            # 步骤1: 连接设备（带重试）
            if not await self.connect_with_retry():
                return False
            
            # 步骤2: 初始打开侦听
            if not await self.setup_notifications():
                return False
            
            # 等待一下，看看初始的设备信息
            print("\n📋 查看初始设备信息...")
            await asyncio.sleep(2)
            
            if self.device_info:
                print("✅ 收到初始设备信息")
                self.display_device_info(self.device_info)
            else:
                print("⚠️  未收到初始设备信息，继续测试...")
            
            # 步骤3: 发送配置指令
            print("\n" + "="*80)
            print("📤 开始发送配置指令")
            print("="*80)
            
            command_delay = self.test_config['config_save']['command_delay']
            
            for i, test_config in enumerate(self.test_configs, 1):
                print(f"\n📝 配置 {i}/{len(self.test_configs)}: {test_config.name}")
                
                # 发送指令
                if not await self.send_command(test_config.command_bytes, test_config.description):
                    print(f"❌ 发送配置 {test_config.name} 失败")
                    return False
                
                # 指令间等待
                if i < len(self.test_configs):  # 最后一个指令后不等待
                    print(f"⏳ 等待 {command_delay} 秒...")
                    await asyncio.sleep(command_delay)
            
            # 步骤4: 关闭侦听
            await self.stop_notifications()
            
            # 步骤5: 重新打开侦听
            print("\n" + "="*80)
            print("🔄 重新打开侦听")
            print("="*80)
            
            # 重置设备信息接收标志
            self.device_info_received = False
            self.device_info = None
            
            # 稍微等待一下
            reconnect_delay = self.test_config['config_save']['reconnect_delay']
            print(f"⏳ 等待 {reconnect_delay} 秒后重新打开侦听...")
            await asyncio.sleep(reconnect_delay)
            
            if not await self.setup_notifications():
                return False
            
            # 步骤6: 等待新的设备信息
            print("\n⏱️ 等待接收更新后的设备信息...")
            await asyncio.sleep(2)
            
            if not self.device_info_received:
                print("⚠️  未自动收到设备信息，尝试等待...")
                if not await self.wait_for_device_info():
                    print("❌ 未收到更新后的设备信息")
                    return False
            
            # 步骤7: 验证配置保存结果
            self.test_results = self.verify_config_save()
            
            # 步骤8: 显示测试总结
            self.display_test_summary()
            
            # 检查总体结果
            all_passed = all(result.passed for result in self.test_results) if self.test_results else False
            
            return all_passed
            
        except Exception as e:
            print(f"❌ 测试过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return False
            
        finally:
            # 清理资源
            print("\n" + "="*50)
            print("测试结束，开始清理...")
            print("="*50)
            
            # 停止侦听
            await self.stop_notifications()
            
            # 断开连接
            if self.client and self.client.is_connected:
                try:
                    await self.client.disconnect()
                    print("✅ 设备已断开连接")
                except Exception as e:
                    print(f"❌ 断开连接失败: {e}")
    
    def display_test_summary(self):
        """显示测试总结"""
        print("\n" + "="*80)
        print("📊 配置保存功能测试总结")
        print("="*80)
        
        if not self.test_results:
            print("❌ 没有测试结果")
            return
        
        # 统计结果
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result.passed)
        failed_tests = total_tests - passed_tests
        
        print(f"总测试项: {total_tests}")
        print(f"通过项: {passed_tests}")
        print(f"失败项: {failed_tests}")
        print()
        
        # 显示详细结果
        for i, result in enumerate(self.test_results, 1):
            status = "✅ 通过" if result.passed else "❌ 失败"
            print(f"{i}. {result.config_name}: {status}")
            
            for field, expected_value in result.expected_values.items():
                actual_value = result.actual_values.get(field, "N/A")
                field_status = "✓" if actual_value == expected_value else "✗"
                print(f"    {field_status} {field}: 期望={expected_value}, 实际={actual_value}")
            
            print(f"   描述: {result.description}")
            print()
        
        # 显示当前设备配置
        if self.device_info:
            print("📋 当前设备配置信息:")
            print(f"   心率采样率: {self.device_info.hr_sample_rate} Hz")
            print(f"   ECG采样率: {self.device_info.ecg_sample_rate} Hz")
            print(f"   ECG增益: {self.device_info.gain}")
            print(f"   温湿度周期: {self.device_info.temp_humidity_interval} 秒")
            print(f"   电量采集周期: {self.device_info.battery_interval} 秒")
            print()
        
        # 总体评价
        if failed_tests == 0:
            print("🎉 所有配置保存测试通过！")
            print("✅ 配置信息保存功能正常")
        else:
            print(f"⚠️  有 {failed_tests} 项配置保存失败")
            print("❌ 配置信息保存功能存在问题")
        
        print("="*80)

async def main():
    """主函数"""
    print("心电衣配置信息保存功能测试工具")
    print("版本: 2.1 (带重试连接的配置驱动版)")
    print()
    
    print("说明:")
    print("  1. 所有测试配置从 config.yaml 文件读取")
    print("  2. 自动验证设备信息中的配置值")
    print("  3. 支持多个字段的验证")
    print("  4. 按照配置文件进行连接重试")
    print()
    
    # 显示配置文件信息
    try:
        with open("config.yaml", 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
        
        runtime_config = config_data['runtime']
        print("运行时配置:")
        print(f"  连接超时: {runtime_config['timeout']}秒")
        print(f"  最大重试次数: {runtime_config['max_reconnect']}")
        print(f"  日志级别: {runtime_config['log_level']}")
        
    except Exception as e:
        print(f"⚠️  无法读取配置文件: {e}")
    
    print()
    
    # 确认是否继续
    confirm = input("是否开始测试? (y/n): ").strip().lower()
    if confirm != 'y':
        print("测试已取消")
        return
    
    # 创建测试器并运行测试
    try:
        tester = ECGConfigSaveTester("config.yaml")
        success = await tester.run_test()
        
        print("\n" + "="*80)
        if success:
            print("🎉 测试成功！所有配置保存功能正常")
        else:
            print("❌ 测试失败！配置保存功能存在问题")
        print("="*80)
        
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n程序运行错误: {e}")
        import traceback
        traceback.print_exc()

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
