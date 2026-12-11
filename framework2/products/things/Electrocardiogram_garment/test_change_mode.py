import asyncio
import struct
import time
import yaml
import logging
from bleak import BleakClient, BleakScanner
from typing import Optional, List, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum

class DeviceMode(Enum):
    """设备工作模式枚举"""
    UNKNOWN = 0
    HEART_RATE = 1
    ECG = 2
    TEMP_HUMIDITY = 3

@dataclass
class DataRecord:
    """数据记录类"""
    timestamp: float
    mode: DeviceMode
    raw_data: bytes
    parsed_data: Dict[str, Any]
    
class ECGClothingMonitor:
    def __init__(self, config_path: str = "config.yaml"):
        """初始化监测器"""
        self.config_path = config_path
        self.client: Optional[BleakClient] = None
        self.is_connected = False
        self.data_count = 0
        self.current_mode = DeviceMode.UNKNOWN
        self.data_records: List[DataRecord] = []
        self.last_receive_time: Optional[float] = None
        self.packet_counter = {}  # 包序号计数器，用于检测丢包
        
        # 先设置基础日志
        self.logger = logging.getLogger(__name__)
        
        # 然后加载配置
        self.load_config(config_path)
        
    def load_config(self, config_path: str):
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # 解析设备配置
            device_cfg = config_data['device']
            self.mac_address = device_cfg['mac_address'].upper()
            self.service_uuid = device_cfg['service_uuid'].lower()
            self.write_char_uuid = device_cfg['write_char_uuid'].lower()
            self.notify_char_uuid = device_cfg['notify_char_uuid'].lower()
            
            # 解析指令
            commands = config_data['commands']
            self.set_period_cmd = bytes.fromhex(commands['set_period_3s'])
            self.switch_to_ecg_cmd = bytes.fromhex(commands['switch_to_ecg_mode'])
            self.switch_to_hr_cmd = bytes.fromhex(commands['switch_to_hr_mode'])
            
            # 解析数据格式配置
            self.data_formats = config_data['data_formats']
            self.hr_format = self.data_formats['heart_rate']
            self.temp_format = self.data_formats['temperature_humidity']
            
            # 解析测试配置
            self.test_config = config_data.get('test', {})
            
            # 设置日志级别
            log_level = config_data.get('runtime', {}).get('log_level', 'INFO')
            logging.getLogger().setLevel(getattr(logging, log_level))
            
            # 保存完整配置
            self.config = config_data
            
            self.logger.info("配置文件加载成功")
            
        except KeyError as e:
            raise RuntimeError(f"配置文件中缺少必要的键: {e}")
        except yaml.YAMLError as e:
            raise RuntimeError(f"YAML解析错误: {e}")
        except Exception as e:
            raise RuntimeError(f"加载配置文件失败: {e}")
    
    def parse_temperature_humidity(self, data: bytes) -> Optional[Dict[str, Any]]:
        """解析温湿度数据"""
        try:
            fmt = self.temp_format
            
            # 检查数据长度是否足够
            if len(data) < 7:
                self.logger.debug(f"温湿度数据长度不足: {len(data)} bytes, 需要至少7字节")
                return None
            
            # 检查数据类型
            data_type = data[fmt['data_type_offset']]
            if data_type != fmt['data_type']:
                self.logger.debug(f"非温湿度数据类型: 0x{data_type:02x}")
                return None
            
            # 确保温度数据有足够的长度
            temp_start = fmt['temp_offset']
            if len(data) < temp_start + 2:
                self.logger.warning(f"数据长度不足以解析温度: {len(data)} bytes")
                return None
            
            # 解析温度 - 使用更安全的方式
            try:
                temp_bytes = data[temp_start:temp_start+2]
                if len(temp_bytes) == 2:
                    temp_raw = struct.unpack('>h', temp_bytes)[0]
                    temperature = temp_raw / 100.0
                else:
                    self.logger.warning(f"温度数据长度不足: {len(temp_bytes)} bytes")
                    return None
            except struct.error as e:
                self.logger.error(f"解析温度数据失败: {e}")
                return None
            
            # 检查其他字段的位置
            if len(data) <= fmt['humidity_offset']:
                self.logger.warning(f"数据长度不足以解析湿度")
                return None
            humidity = data[fmt['humidity_offset']]
            
            if len(data) <= fmt['battery_raw_offset']:
                self.logger.warning(f"数据长度不足以解析电量")
                return None
            battery_raw = data[fmt['battery_raw_offset']]
            battery_voltage = battery_raw / 100.0 + 1
            
            if len(data) <= fmt['battery_percent_offset']:
                self.logger.warning(f"数据长度不足以解析电量百分比")
                return None
            battery_percent_raw = data[fmt['battery_percent_offset']]
            battery_percent = battery_percent_raw * 10
            
            return {
                'temperature': temperature,
                'humidity': humidity,
                'battery_voltage': battery_voltage,
                'battery_percent': battery_percent,
                'data_length': len(data)
            }
            
        except Exception as e:
            self.logger.error(f"解析温湿度数据失败: {e}, 数据: {data.hex() if data else '空数据'}")
            return None
    
    def parse_heart_rate_data(self, data: bytes) -> Optional[Dict[str, Any]]:
        """解析心率/心电数据"""
        try:
            fmt = self.hr_format
            
            # 检查数据长度是否足够
            if len(data) < 6:
                self.logger.debug(f"心率数据长度不足: {len(data)} bytes, 需要至少6字节")
                return None
            
            # 检查数据类型
            data_type = data[fmt['data_type_offset']]
            if data_type != fmt['data_type']:
                self.logger.debug(f"非心率数据类型: 0x{data_type:02x}, 期望: 0x{fmt['data_type']:02x}")
                return None
            
            # 检查长度字段位置
            if len(data) <= fmt['length_offset']:
                self.logger.warning(f"数据长度不足以解析长度字段")
                return None
            
            # 解析数据长度
            data_len = data[fmt['length_offset']]
            
            # 检查包序号位置
            if len(data) <= fmt['packet_seq_offset']:
                self.logger.warning(f"数据长度不足以解析包序号")
                return None
            packet_seq = data[fmt['packet_seq_offset']]
            
            # 检查心率位置
            if len(data) <= fmt['heart_rate_offset']:
                self.logger.warning(f"数据长度不足以解析心率")
                return None
            heart_rate_byte = data[fmt['heart_rate_offset']]
            heart_rate = heart_rate_byte if heart_rate_byte != 0xff else None
            
            # 检查呼吸位置
            if len(data) <= fmt['respiration_offset']:
                self.logger.warning(f"数据长度不足以解析呼吸")
                return None
            respiration_byte = data[fmt['respiration_offset']]
            respiration = respiration_byte if respiration_byte != 0 else None
            
            # 检查贴合度位置
            if len(data) <= fmt['fit_degree_offset']:
                self.logger.warning(f"数据长度不足以解析贴合度")
                return None
            fit_degree = data[fmt['fit_degree_offset']]
            
            # 判断当前模式
            mode = DeviceMode.ECG if data_len > 4 else DeviceMode.HEART_RATE
            
            # 解析心电数据（如果存在）
            ecg_data = None
            ecg_data_length = 0
            
            if mode == DeviceMode.ECG and fmt['ecg_data_offset'] < len(data):
                ecg_data = data[fmt['ecg_data_offset']:]
                ecg_data_length = len(ecg_data)
                self.logger.debug(f"收到心电数据: {ecg_data_length} 字节")
            
            # 检查丢包
            if packet_seq in self.packet_counter:
                expected_seq = (self.packet_counter[packet_seq] + 1) % 256
                if packet_seq != expected_seq:
                    self.logger.warning(f"检测到丢包！期望包序号: {expected_seq}, 实际: {packet_seq}")
            
            self.packet_counter[packet_seq] = packet_seq
            
            result = {
                'mode': mode,
                'data_length': data_len,
                'total_length': len(data),
                'packet_seq': packet_seq,
                'heart_rate': heart_rate,
                'respiration': respiration,
                'fit_degree': fit_degree,
                'ecg_data_length': ecg_data_length,
            }
            
            # 更新当前模式
            self.current_mode = mode
            
            return result
            
        except Exception as e:
            self.logger.error(f"解析心率数据失败: {e}, 数据: {data.hex() if data else '空数据'}")
            return None
    
    def notification_handler(self, sender: int, data: bytes):
        """通知处理回调函数"""
        try:
            current_time = time.time()
            
            # 记录原始数据
            raw_data_hex = data.hex()
            self.logger.debug(f"收到通知: {raw_data_hex}")
            
            # 计算时间间隔
            interval = None
            if self.last_receive_time is not None:
                interval = current_time - self.last_receive_time
            self.last_receive_time = current_time
            
            parsed_data = None
            mode = DeviceMode.UNKNOWN
            
            # 先检查数据是否为空
            if not data:
                self.logger.warning("收到空数据")
                return
            
            # 根据第一个字节判断数据类型
            try:
                if len(data) > 0:
                    data_type = data[0]
                    
                    # 根据文档，0x01是心率/心电数据，0x03是温湿度数据
                    if data_type == 0x01:
                        parsed_data = self.parse_heart_rate_data(data)
                        if parsed_data:
                            mode = parsed_data['mode']
                    elif data_type == 0x03:
                        parsed_data = self.parse_temperature_humidity(data)
                        if parsed_data:
                            mode = DeviceMode.TEMP_HUMIDITY
                    else:
                        self.logger.warning(f"未知数据类型: 0x{data_type:02x}")
                        mode = DeviceMode.UNKNOWN
            except Exception as parse_error:
                self.logger.error(f"解析数据类型失败: {parse_error}")
                # 显示原始数据以便调试
                print(f"\n⚠️  无法解析的原始数据: {raw_data_hex}")
                return
            
            if parsed_data is None:
                # 如果是未知数据，仍然记录
                self.logger.debug(f"无法解析的数据，记录原始数据: {raw_data_hex}")
                parsed_data = {'raw_data': raw_data_hex, 'error': '无法解析'}
            
            # 创建记录
            record = DataRecord(
                timestamp=current_time,
                mode=mode,
                raw_data=data,
                parsed_data=parsed_data
            )
            self.data_records.append(record)
            self.data_count += 1
            
            # 输出结果
            self.display_received_data(record, interval, raw_data_hex)
            
        except Exception as e:
            self.logger.error(f"处理通知失败: {e}", exc_info=True)
            # 显示错误发生时的原始数据
            if 'data' in locals():
                print(f"\n❌ 处理数据时发生错误，原始数据: {data.hex()}")
    
    def display_received_data(self, record: DataRecord, interval: Optional[float], raw_data_hex: str):
        """显示接收到的数据"""
        try:
            timestamp_str = time.strftime('%H:%M:%S')
            
            # 总是显示原始数据
            print(f"\n[{timestamp_str}] 第{self.data_count}条数据:")
            print(f"  原始数据: {raw_data_hex}")
            
            if record.mode == DeviceMode.TEMP_HUMIDITY:
                data = record.parsed_data
                if 'temperature' in data:
                    print(f"  类型: 温湿度数据")
                    print(f"  温度: {data['temperature']:.2f}℃")
                    print(f"  湿度: {data['humidity']}%")
                    print(f"  电压: {data['battery_voltage']:.2f}V")
                    print(f"  电量: {data['battery_percent']}%")
                    print(f"  数据长度: {data.get('data_length', len(record.raw_data))} 字节")
                else:
                    print(f"  类型: 温湿度数据 (解析不完整)")
                    
            elif record.mode == DeviceMode.HEART_RATE:
                data = record.parsed_data
                print(f"  类型: 心率模式数据")
                print(f"  数据长度字段: {data.get('data_length', 'N/A')}")
                print(f"  总长度: {data.get('total_length', len(record.raw_data))} 字节")
                print(f"  包序号: {data.get('packet_seq', 'N/A')}")
                
                heart_rate = data.get('heart_rate')
                if heart_rate is not None:
                    print(f"  心率: {heart_rate} bpm")
                else:
                    print(f"  心率: N/A (0xff)")
                    
                respiration = data.get('respiration')
                if respiration is not None:
                    print(f"  呼吸: {respiration} bpm")
                else:
                    print(f"  呼吸: N/A (0x00)")
                    
                print(f"  贴合度: {data.get('fit_degree', 'N/A')}/255")
                
            elif record.mode == DeviceMode.ECG:
                data = record.parsed_data
                print(f"  类型: 心电模式数据")
                print(f"  数据长度字段: {data.get('data_length', 'N/A')}")
                print(f"  总长度: {data.get('total_length', len(record.raw_data))} 字节")
                print(f"  包序号: {data.get('packet_seq', 'N/A')}")
                
                heart_rate = data.get('heart_rate')
                if heart_rate is not None:
                    print(f"  心率: {heart_rate} bpm")
                else:
                    print(f"  心率: N/A (0xff)")
                    
                respiration = data.get('respiration')
                if respiration is not None:
                    print(f"  呼吸: {respiration} bpm")
                else:
                    print(f"  呼吸: N/A (0x00)")
                    
                print(f"  贴合度: {data.get('fit_degree', 'N/A')}/255")
                print(f"  心电数据长度: {data.get('ecg_data_length', 0)} 字节")
                
            else:
                # 未知数据
                print(f"  类型: 未知数据")
                if 'error' in record.parsed_data:
                    print(f"  错误: {record.parsed_data['error']}")
            
            if interval is not None:
                print(f"  接收间隔: {interval:.3f}秒")
            
            print("  " + "-" * 30)
            
        except Exception as e:
            self.logger.error(f"显示数据失败: {e}")
            print(f"\n⚠️  显示数据时出错，原始数据: {raw_data_hex}")
    
    async def connect_device(self, max_retries: int = None):
        """连接设备"""
        if max_retries is None:
            max_retries = self.config.get('runtime', {}).get('max_reconnect', 3)
        
        for attempt in range(max_retries):
            try:
                self.logger.info(f"尝试连接设备 {self.mac_address} (尝试 {attempt+1}/{max_retries})...")
                
                # 扫描并连接设备
                device = await BleakScanner.find_device_by_address(
                    self.mac_address, 
                    timeout=self.config.get('runtime', {}).get('timeout', 30.0)
                )
                
                if device is None:
                    self.logger.error(f"未找到设备 {self.mac_address}")
                    continue
                
                self.client = BleakClient(device)
                await self.client.connect()
                
                # 检查服务
                services = await self.client.get_services()
                target_service = None
                
                for service in services:
                    if service.uuid.lower() == self.service_uuid:
                        target_service = service
                        break
                
                if target_service is None:
                    self.logger.error(f"未找到服务 {self.service_uuid}")
                    await self.client.disconnect()
                    continue
                
                # 检查特征
                write_char = None
                notify_char = None
                
                for char in target_service.characteristics:
                    if char.uuid.lower() == self.write_char_uuid:
                        write_char = char
                    elif char.uuid.lower() == self.notify_char_uuid:
                        notify_char = char
                
                if write_char is None or notify_char is None:
                    self.logger.error("未找到所需的特征")
                    await self.client.disconnect()
                    continue
                
                self.is_connected = True
                self.logger.info(f"成功连接到设备 {self.mac_address}")
                return True
                
            except Exception as e:
                self.logger.error(f"连接失败: {e}")
                if self.client:
                    await self.client.disconnect()
                await asyncio.sleep(2)  # 等待后重试
        
        return False
    
    async def setup_notifications(self):
        """设置通知"""
        try:
            # 开启通知
            await self.client.start_notify(
                self.notify_char_uuid,
                self.notification_handler
            )
            self.logger.info("通知已开启")
            return True
        except Exception as e:
            self.logger.error(f"开启通知失败: {e}")
            return False
    
    async def send_command(self, command: bytes):
        """发送指令"""
        try:
            await self.client.write_gatt_char(
                self.write_char_uuid,
                command,
                response=True
            )
            self.logger.info(f"指令发送成功: {command.hex()}")
            return True
        except Exception as e:
            self.logger.error(f"发送指令失败: {e}")
            return False
    
    async def test_mode_switching(self):
        """测试心率/心电模式切换"""
        print("\n" + "="*60)
        print("开始测试心率/心电模式切换功能")
        print("="*60)
        
        try:
            # 1. 初始状态测试（应该是心率模式）
            print("\n📊 步骤1: 初始状态测试（预期：心率模式）")
            print("等待5秒接收初始数据...")
            await asyncio.sleep(5)
            
            # 统计接收到的数据类型
            hr_count = sum(1 for r in self.data_records if r.mode == DeviceMode.HEART_RATE)
            ecg_count = sum(1 for r in self.data_records if r.mode == DeviceMode.ECG)
            temp_count = sum(1 for r in self.data_records if r.mode == DeviceMode.TEMP_HUMIDITY)
            
            print(f"  总接收数据: {len(self.data_records)} 条")
            print(f"  心率数据: {hr_count} 条")
            print(f"  心电数据: {ecg_count} 条")
            print(f"  温湿度数据: {temp_count} 条")
            
            if hr_count > 0:
                print("  ✅ 初始状态为心率模式")
            else:
                print("  ⚠️  初始状态可能不是心率模式")
            
            # 2. 切换到心电模式
            print("\n📊 步骤2: 切换到心电模式")
            print("发送切换指令: 01ff")
            
            # 清空之前的数据记录
            self.data_records.clear()
            self.data_count = 0
            
            if not await self.send_command(self.switch_to_ecg_cmd):
                return False
            
            print("等待3秒让设备切换模式...")
            await asyncio.sleep(3)
            
            # 测试心电模式
            test_duration = self.test_config.get('mode_switch', {}).get('ecg_mode_test_time', 10)
            print(f"开始心电模式测试，持续{test_duration}秒...")
            
            start_time = time.time()
            while time.time() - start_time < test_duration:
                await asyncio.sleep(1)
            
            # 统计心电模式数据
            ecg_data = [r for r in self.data_records if r.mode == DeviceMode.ECG]
            hr_data = [r for r in self.data_records if r.mode == DeviceMode.HEART_RATE]
            
            print(f"  接收到心电数据: {len(ecg_data)} 条")
            print(f"  接收到心率数据: {len(hr_data)} 条")
            
            if len(ecg_data) > 0:
                print("  ✅ 成功切换到心电模式")
                
                # 检查心电数据长度
                for i, record in enumerate(ecg_data[:3]):  # 检查前3条数据
                    data_len = len(record.raw_data)
                    expected_len = self.hr_format['ecg_total_bytes']
                    if data_len >= expected_len:
                        print(f"  示例{i+1}: 心电数据长度正确: {data_len} 字节")
                    else:
                        print(f"  示例{i+1}: 心电数据长度可能有问题: {data_len} 字节, 期望: {expected_len} 字节")
            else:
                print("  ❌ 切换到心电模式失败")
            
            # 3. 切换回心率模式
            print("\n📊 步骤3: 切换回心率模式")
            print("发送切换指令: 0100")
            
            # 清空之前的数据记录
            self.data_records.clear()
            self.data_count = 0
            
            if not await self.send_command(self.switch_to_hr_cmd):
                return False
            
            print("等待3秒让设备切换模式...")
            await asyncio.sleep(3)
            
            # 测试心率模式
            test_duration = self.test_config.get('mode_switch', {}).get('hr_mode_test_time', 10)
            print(f"开始心率模式测试，持续{test_duration}秒...")
            
            start_time = time.time()
            while time.time() - start_time < test_duration:
                await asyncio.sleep(1)
            
            # 统计心率模式数据
            ecg_data = [r for r in self.data_records if r.mode == DeviceMode.ECG]
            hr_data = [r for r in self.data_records if r.mode == DeviceMode.HEART_RATE]
            
            print(f"  接收到心率数据: {len(hr_data)} 条")
            print(f"  接收到心电数据: {len(ecg_data)} 条")
            
            if len(hr_data) > 0:
                print("  ✅ 成功切换回心率模式")
                
                # 检查心率数据长度
                for i, record in enumerate(hr_data[:3]):  # 检查前3条数据
                    data_len = len(record.raw_data)
                    expected_len = self.hr_format['hr_total_bytes']
                    if data_len == expected_len:
                        print(f"  示例{i+1}: 心率数据长度正确: {data_len} 字节")
                    else:
                        print(f"  示例{i+1}: 心率数据长度可能有问题: {data_len} 字节, 期望: {expected_len} 字节")
            else:
                print("  ❌ 切换回心率模式失败")
            
            return True
            
        except Exception as e:
            self.logger.error(f"模式切换测试失败: {e}")
            return False
    
    def analyze_mode_switch_results(self):
        """分析模式切换测试结果"""
        print("\n" + "="*60)
        print("模式切换测试结果分析")
        print("="*60)
        
        # 按模式分组数据
        hr_data = [r for r in self.data_records if r.mode == DeviceMode.HEART_RATE]
        ecg_data = [r for r in self.data_records if r.mode == DeviceMode.ECG]
        temp_data = [r for r in self.data_records if r.mode == DeviceMode.TEMP_HUMIDITY]
        unknown_data = [r for r in self.data_records if r.mode == DeviceMode.UNKNOWN]
        
        print(f"\n📊 数据统计:")
        print(f"  总数据条数: {len(self.data_records)}")
        print(f"  心率数据: {len(hr_data)} 条")
        print(f"  心电数据: {len(ecg_data)} 条")
        print(f"  温湿度数据: {len(temp_data)} 条")
        print(f"  未知数据: {len(unknown_data)} 条")
        
        # 显示各种模式的数据示例
        if hr_data:
            print(f"\n💓 心率数据示例 (共{len(hr_data)}条):")
            for i, record in enumerate(hr_data[:3]):
                data = record.parsed_data
                print(f"  示例{i+1}: {record.raw_data.hex()}")
                if 'packet_seq' in data:
                    print(f"      包序号={data['packet_seq']}, "
                          f"心率={data.get('heart_rate', 'N/A')}, "
                          f"贴合度={data.get('fit_degree', 'N/A')}")
        
        if ecg_data:
            print(f"\n📈 心电数据示例 (共{len(ecg_data)}条):")
            for i, record in enumerate(ecg_data[:2]):
                data = record.parsed_data
                # 只显示前20字节
                data_preview = record.raw_data[:20].hex() + "..." if len(record.raw_data) > 20 else record.raw_data.hex()
                print(f"  示例{i+1}: {data_preview}")
                if 'packet_seq' in data:
                    print(f"      包序号={data['packet_seq']}, "
                          f"心率={data.get('heart_rate', 'N/A')}, "
                          f"心电数据长度={data.get('ecg_data_length', 0)}字节")
        
        if unknown_data:
            print(f"\n❓ 未知数据示例 (共{len(unknown_data)}条):")
            for i, record in enumerate(unknown_data[:3]):
                print(f"  示例{i+1}: {record.raw_data.hex()}")
    
    async def run_mode_switch_test(self):
        """运行模式切换测试"""
        try:
            # 连接设备
            if not await self.connect_device():
                self.logger.error("无法连接到设备，程序退出")
                return False
            
            # 设置通知
            if not await self.setup_notifications():
                self.logger.error("设置通知失败")
                return False
            
            print("\n设备已连接，开始接收数据...")
            print("等待3秒接收初始数据...")
            await asyncio.sleep(3)
            
            # 运行模式切换测试
            success = await self.test_mode_switching()
            
            # 分析结果
            self.analyze_mode_switch_results()
            
            return success
            
        except KeyboardInterrupt:
            self.logger.info("用户中断测试")
            return False
        except Exception as e:
            self.logger.error(f"测试过程中发生错误: {e}")
            return False
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.client and self.is_connected:
                # 停止通知
                await self.client.stop_notify(self.notify_char_uuid)
                # 断开连接
                await self.client.disconnect()
                self.logger.info("设备已断开连接")
        except Exception as e:
            self.logger.error(f"清理资源时发生错误: {e}")

def main():
    """主函数"""
    # 设置基础日志格式
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    try:
        # 创建并运行监控器
        monitor = ECGClothingMonitor("config.yaml")
        
        print("="*60)
        print("心电衣心率/心电模式切换测试")
        print("="*60)
        print("设备地址:", monitor.mac_address)
        print("开始时间:", time.strftime('%Y-%m-%d %H:%M:%S'))
        print("="*60)
        
        # 运行模式切换测试
        success = asyncio.run(monitor.run_mode_switch_test())
        
        if success:
            print("\n✅ 模式切换测试完成！")
        else:
            print("\n❌ 模式切换测试失败！")
        
    except RuntimeError as e:
        print(f"配置错误: {e}")
    except Exception as e:
        print(f"程序运行失败: {e}")

if __name__ == "__main__":
    main()