#!/usr/bin/env python3
"""
心电衣ECG采样率测试工具
测试步骤：
1. 连接设备（使用config.yaml中的original_mac_address，支持重试）
2. 发送采样率设置指令（从config.yaml读取）
3. 切换到心电模式
4. 收集5分钟的心电数据
5. 计算实际采样率：心电数据条数 × 100 ÷ 时间差(秒)
"""

import asyncio
import time
import yaml
import struct
from datetime import datetime, timedelta
from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError
from typing import Optional, Dict, Any, List, Tuple
import logging
import json

class ECGSampleRateTester:
    """ECG采样率测试器"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config_data: Dict[str, Any] = {}
        
        # 设备连接相关
        self.client: Optional[BleakClient] = None
        self.device_address: Optional[str] = None
        self.is_connected = False
        
        # 数据收集相关
        self.ecg_data: List[Tuple[float, int, bytes]] = []  # (timestamp, packet_seq, ecg_data)
        self.collection_start_time: Optional[float] = None
        self.data_received_count = 0
        
        # 采样率相关
        self.target_sample_rate: Optional[int] = None
        self.sample_rate_command: Optional[str] = None
        
        # 连接重试相关
        self.max_reconnect = 5  # 默认重试次数
        self.reconnect_delay = 2  # 重试延迟（秒）
        
        # 加载配置
        self.load_config()
        
        # 设置日志
        self.setup_logging()
        
        # 心电数据格式
        self.ecg_data_format = self.config_data['data_formats']['heart_rate']
        
        # 测试配置
        self.test_config = self.config_data.get('test', {}).get('ecg_sample_rate_test', {})
        
        # 设置默认测试配置
        if not self.test_config:
            self.test_config = {
                'collection_duration': 300,
                'command_delay': 1,
                'reconnect_delay': 1,
                'save_raw_data': True,
                'error_tolerance': 5
            }
    
    def setup_logging(self):
        """设置日志"""
        log_level = self.config_data['runtime']['log_level']
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        self.logger = logging.getLogger(__name__)
    
    def load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = yaml.safe_load(f)
            
            print(f"✅ 配置文件 {self.config_path} 加载成功")
            
            # 获取设备配置
            self.device_config = self.config_data['device']
            
            # 设置默认设备地址为original_mac_address
            self.default_device_address = self.device_config['original_mac_address'].upper()
            
            # 获取指令配置
            self.commands = self.config_data['commands']
            
            # 获取UUID
            self.service_uuid = self.device_config['service_uuid']
            self.write_char_uuid = self.device_config['write_char_uuid']
            self.notify_char_uuid = self.device_config['notify_char_uuid']
            
            # 从配置文件读取采样率指令
            self.sample_rate_commands = self.commands.get('ecg_sample_rate_commands', {})
            if not self.sample_rate_commands:
                # 如果没有配置，使用默认值
                self.sample_rate_commands = {
                    128: "0801010170",
                    256: "0801010160",
                    512: "0801010150"
                }
            
            # 模式切换指令
            self.switch_to_ecg_mode = self.commands['switch_to_ecg_mode']
            
            # 获取测试配置
            self.test_config = self.config_data.get('test', {}).get('ecg_sample_rate_test', {})
            
            # 获取运行时配置
            runtime_config = self.config_data.get('runtime', {})
            self.max_reconnect = runtime_config.get('max_reconnect', 5)
            self.connection_timeout = runtime_config.get('timeout', 30.0)
            
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            raise
    
    async def connect_to_device_with_retry(self, device_address: str) -> bool:
        """连接到设备，支持重试机制"""
        attempt = 1
        
        while attempt <= self.max_reconnect:
            try:
                print(f"\n🔗 正在连接设备 (尝试 {attempt}/{self.max_reconnect}): {device_address}")
                
                self.client = BleakClient(device_address)
                await self.client.connect(timeout=self.connection_timeout)
                
                # 检查服务
                services = await self.client.get_services()
                service_found = any(str(s.uuid).lower() == self.service_uuid.lower() for s in services)
                
                if not service_found:
                    print(f"❌ 未找到服务UUID: {self.service_uuid}")
                    await self.disconnect_device()
                    attempt += 1
                    if attempt <= self.max_reconnect:
                        print(f"⏳ 等待 {self.reconnect_delay} 秒后重试...")
                        await asyncio.sleep(self.reconnect_delay)
                    continue
                
                self.is_connected = True
                self.device_address = device_address
                print(f"✅ 成功连接到设备 (第{attempt}次尝试)")
                return True
                
            except BleakError as e:
                print(f"❌ 连接失败 (尝试 {attempt}/{self.max_reconnect}): {e}")
                attempt += 1
                if attempt <= self.max_reconnect:
                    print(f"⏳ 等待 {self.reconnect_delay} 秒后重试...")
                    await asyncio.sleep(self.reconnect_delay)
            except Exception as e:
                print(f"❌ 连接过程中出错 (尝试 {attempt}/{self.max_reconnect}): {e}")
                attempt += 1
                if attempt <= self.max_reconnect:
                    print(f"⏳ 等待 {self.reconnect_delay} 秒后重试...")
                    await asyncio.sleep(self.reconnect_delay)
        
        print(f"❌ 连接失败，已尝试 {self.max_reconnect} 次，放弃连接")
        return False
    
    def parse_heart_rate_data(self, data: bytes) -> Dict[str, Any]:
        """解析心率/心电数据"""
        try:
            data_format = self.ecg_data_format
            
            # 检查数据类型
            data_type = data[data_format['data_type_offset']]
            if data_type != data_format['data_type']:
                self.logger.warning(f"数据类型不匹配: 期望0x{data_format['data_type']:02X}, 实际0x{data_type:02X}")
                return None
            
            # 数据长度
            data_length = data[data_format['length_offset']]
            
            # 包序号
            packet_seq = data[data_format['packet_seq_offset']]
            
            # 心率
            heart_rate = data[data_format['heart_rate_offset']]
            if heart_rate == 0xFF:
                heart_rate = None  # 不传心率
            
            # 呼吸
            respiration = data[data_format['respiration_offset']]
            if respiration == 0:
                respiration = None  # 不传呼吸
            
            # 贴合度
            fit_degree = data[data_format['fit_degree_offset']]
            
            # 提取心电数据
            ecg_data_start = data_format['ecg_data_offset']
            
            # 判断数据包类型：心率模式还是心电模式
            if data_length == 4:  # 心率模式，无心电数据
                total_bytes = data_format['hr_total_bytes']
                ecg_data = None
            else:  # 心电模式
                total_bytes = data_format['ecg_total_bytes']
                ecg_data = data[ecg_data_start:ecg_data_start + 200]
            
            return {
                'data_type': data_type,
                'data_length': data_length,
                'packet_seq': packet_seq,
                'heart_rate': heart_rate,
                'respiration': respiration,
                'fit_degree': fit_degree,
                'ecg_data': ecg_data,
                'total_bytes': total_bytes,
                'raw_data': data
            }
            
        except Exception as e:
            self.logger.error(f"解析心电数据失败: {e}")
            return None
    
    def notification_handler(self, sender: int, data: bytes):
        """通知数据处理器"""
        try:
            current_time = time.time()
            parsed_data = self.parse_heart_rate_data(data)
            
            if parsed_data and parsed_data['ecg_data']:
                # 存储心电数据
                self.ecg_data.append((
                    current_time,
                    parsed_data['packet_seq'],
                    parsed_data['ecg_data']
                ))
                self.data_received_count += 1
                
                # 显示进度
                if self.collection_start_time:
                    elapsed = current_time - self.collection_start_time
                    remaining = self.test_config.get('collection_duration', 300) - elapsed
                    progress = elapsed / self.test_config.get('collection_duration', 300) * 100
                    
                    if self.data_received_count <= 10 or self.data_received_count % 50 == 0:
                        print(f"\r📊 收到心电包 #{self.data_received_count:4d} | "
                              f"序号: {parsed_data['packet_seq']:3d} | "
                              f"进度: {progress:5.1f}% | "
                              f"已收集: {elapsed:5.1f}s | "
                              f"剩余: {remaining:5.1f}s", end="", flush=True)
            
        except Exception as e:
            self.logger.error(f"处理通知数据失败: {e}")
    
    def calculate_sample_rate(self) -> Tuple[float, Dict[str, Any]]:
        """计算实际采样率"""
        if len(self.ecg_data) < 2:
            print(f"❌ 数据不足，无法计算采样率")
            return 0.0, {}
        
        # 获取第一条和最后一条数据的时间
        first_time = self.ecg_data[0][0]
        last_time = self.ecg_data[-1][0]
        
        # 计算时间差（秒）
        time_diff = last_time - first_time
        
        if time_diff <= 0:
            print(f"❌ 时间差无效: {time_diff:.3f} 秒")
            return 0.0, {}
        
        # 计算总数据条数（每条包含200字节 = 100个心电数据点）
        # 根据文档，200字节心电数据包含100个心电数据点
        total_ecg_points = len(self.ecg_data) * 100
        
        # 计算采样率：心电数据条数 × 100 ÷ 时间差(秒)
        actual_sample_rate = (len(self.ecg_data) * 100) / time_diff
        
        # 检查包序号连续性
        packet_seqs = [packet[1] for packet in self.ecg_data]
        seq_gaps = []
        for i in range(1, len(packet_seqs)):
            expected_seq = (packet_seqs[i-1] + 1) % 256
            actual_seq = packet_seqs[i]
            if expected_seq != actual_seq:
                seq_gaps.append((i, packet_seqs[i-1], actual_seq))
        
        # 从配置获取误差容忍度
        error_tolerance = self.test_config.get('error_tolerance', 5)
        
        # 统计信息
        stats = {
            'total_packets': len(self.ecg_data),
            'total_ecg_points': total_ecg_points,
            'collection_duration': time_diff,
            'first_packet_time': first_time,
            'last_packet_time': last_time,
            'first_packet_seq': packet_seqs[0],
            'last_packet_seq': packet_seqs[-1],
            'expected_packets': self.target_sample_rate * time_diff / 100 if self.target_sample_rate else 0,
            'packet_loss': len(seq_gaps),
            'seq_gaps': seq_gaps,
            'expected_sample_rate': self.target_sample_rate,
            'actual_sample_rate': actual_sample_rate,
            'error_percentage': abs(actual_sample_rate - self.target_sample_rate) / self.target_sample_rate * 100 if self.target_sample_rate else 0,
            'error_tolerance': error_tolerance
        }
        
        return actual_sample_rate, stats
    
    async def disconnect_device(self):
        """断开设备连接"""
        if self.client and self.is_connected:
            try:
                await self.client.disconnect()
                self.is_connected = False
                print(f"✅ 已断开设备连接")
            except Exception as e:
                print(f"❌ 断开连接失败: {e}")
    
    async def send_command_with_retry(self, command_hex: str, max_retries: int = 3) -> bool:
        """发送指令到设备，支持重试"""
        if not self.client or not self.is_connected:
            print(f"❌ 设备未连接，无法发送指令")
            return False
        
        for attempt in range(1, max_retries + 1):
            try:
                # 将十六进制字符串转换为字节
                command_bytes = bytes.fromhex(command_hex)
                
                if attempt == 1:
                    print(f"📤 发送指令: {command_hex}")
                else:
                    print(f"📤 重试发送指令 (尝试 {attempt}/{max_retries}): {command_hex}")
                
                # 发送到写特征
                await self.client.write_gatt_char(self.write_char_uuid, command_bytes, response=True)
                
                print(f"✅ 指令发送成功")
                return True
                
            except Exception as e:
                print(f"❌ 发送指令失败 (尝试 {attempt}/{max_retries}): {e}")
                if attempt < max_retries:
                    await asyncio.sleep(1)  # 等待1秒后重试
        
        print(f"❌ 指令发送失败，已尝试 {max_retries} 次")
        return False
    
    async def start_notifications(self) -> bool:
        """启动通知"""
        if not self.client or not self.is_connected:
            print(f"❌ 设备未连接")
            return False
        
        try:
            # 设置通知处理器
            await self.client.start_notify(self.notify_char_uuid, self.notification_handler)
            print(f"✅ 已启动通知监听")
            return True
            
        except Exception as e:
            print(f"❌ 启动通知失败: {e}")
            return False
    
    async def stop_notifications(self) -> bool:
        """停止通知"""
        if not self.client or not self.is_connected:
            return False
        
        try:
            await self.client.stop_notify(self.notify_char_uuid)
            print(f"✅ 已停止通知监听")
            return True
            
        except Exception as e:
            print(f"❌ 停止通知失败: {e}")
            return False
    
    async def collect_ecg_data(self) -> bool:
        """收集心电数据"""
        duration = self.test_config.get('collection_duration', 300)
        
        print(f"\n📈 开始收集心电数据")
        print(f"   目标时长: {duration} 秒 ({duration//60}分{duration%60}秒)")
        print(f"   开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 重置数据
        self.ecg_data.clear()
        self.data_received_count = 0
        
        # 记录开始时间
        self.collection_start_time = time.time()
        
        try:
            # 等待指定的持续时间
            end_time = self.collection_start_time + duration
            
            while time.time() < end_time:
                remaining = end_time - time.time()
                
                # 每分钟显示一次详细状态
                elapsed = time.time() - self.collection_start_time
                if int(elapsed) % 60 == 0 and int(elapsed) > 0:
                    print(f"\n⏱️  已收集 {elapsed:.1f} 秒 | "
                          f"收到 {self.data_received_count} 个心电包 | "
                          f"剩余 {remaining:.1f} 秒")
                
                # 检查连接状态
                if not self.is_connected:
                    print(f"\n⚠️  连接中断，尝试重新连接...")
                    if await self.connect_to_device_with_retry(self.device_address):
                        # 重新启动通知
                        await self.start_notifications()
                        print(f"✅ 连接恢复，继续收集数据")
                    else:
                        print(f"❌ 重连失败，数据收集中断")
                        return False
                
                await asyncio.sleep(1)
            
            # 收集完成
            print(f"\n✅ 数据收集完成")
            print(f"   结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   总收集时间: {duration} 秒")
            print(f"   收到心电包总数: {self.data_received_count}")
            
            return True
            
        except KeyboardInterrupt:
            print(f"\n🛑 数据收集被用户中断")
            return False
        except Exception as e:
            print(f"\n❌ 数据收集失败: {e}")
            return False
    
    async def run_test_for_sample_rate(self, sample_rate: int, device_address: str) -> bool:
        """为特定采样率运行测试"""
        print(f"\n" + "="*60)
        print(f"🚀 开始ECG采样率测试: {sample_rate}Hz")
        print("="*60)
        
        # 获取对应的指令
        self.target_sample_rate = sample_rate
        self.sample_rate_command = self.sample_rate_commands.get(sample_rate)
        
        if not self.sample_rate_command:
            print(f"❌ 不支持 {sample_rate}Hz 采样率")
            print(f"   配置文件中的采样率指令: {list(self.sample_rate_commands.keys())}")
            return False
        
        try:
            # 步骤1: 连接设备（带重试）
            print(f"\n1️⃣  连接设备 (最大重试次数: {self.max_reconnect})")
            if not await self.connect_to_device_with_retry(device_address):
                return False
            
            # 步骤2: 启动通知监听
            print(f"\n2️⃣  启动通知监听")
            if not await self.start_notifications():
                await self.disconnect_device()
                return False
            
            # 等待1秒确保通知已建立
            command_delay = self.test_config.get('command_delay', 1)
            await asyncio.sleep(command_delay)
            
            # 步骤3: 发送采样率设置指令（带重试）
            print(f"\n3️⃣  设置采样率为 {sample_rate}Hz")
            print(f"   使用指令: {self.sample_rate_command}")
            if not await self.send_command_with_retry(self.sample_rate_command, max_retries=3):
                await self.stop_notifications()
                await self.disconnect_device()
                return False
            
            # 等待指令生效
            await asyncio.sleep(command_delay)
            
            # 步骤4: 切换到心电模式（带重试）
            print(f"\n4️⃣  切换到心电模式")
            print(f"   使用指令: {self.switch_to_ecg_mode}")
            if not await self.send_command_with_retry(self.switch_to_ecg_mode, max_retries=3):
                await self.stop_notifications()
                await self.disconnect_device()
                return False
            
            # 等待模式切换
            await asyncio.sleep(2)
            
            # 步骤5: 收集心电数据（支持连接中断重连）
            print(f"\n5️⃣  收集心电数据")
            if not await self.collect_ecg_data():
                await self.stop_notifications()
                await self.disconnect_device()
                return False
            
            # 步骤6: 停止通知
            print(f"\n6️⃣  停止通知监听")
            await self.stop_notifications()
            
            # 步骤7: 计算采样率
            print(f"\n7️⃣  计算实际采样率")
            actual_sample_rate, stats = self.calculate_sample_rate()
            
            # 显示结果
            self.display_results(sample_rate, actual_sample_rate, stats)
            
            # 步骤8: 保存数据（可选）
            print(f"\n8️⃣  保存测试数据")
            self.save_test_data(sample_rate, actual_sample_rate, stats)
            
            # 步骤9: 断开连接
            print(f"\n9️⃣  断开设备连接")
            await self.disconnect_device()
            
            return True
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 测试被用户中断")
            if self.is_connected:
                await self.stop_notifications()
                await self.disconnect_device()
            return False
        except Exception as e:
            print(f"\n❌ 测试过程中出错: {e}")
            import traceback
            traceback.print_exc()
            if self.is_connected:
                await self.stop_notifications()
                await self.disconnect_device()
            return False
    
    def display_results(self, target_rate: int, actual_rate: float, stats: Dict[str, Any]):
        """显示测试结果"""
        print(f"\n" + "="*60)
        print("🎯 ECG采样率测试结果")
        print("="*60)
        
        error_tolerance = stats.get('error_tolerance', 5)
        
        print(f"\n📊 基本统计:")
        print(f"   目标采样率: {target_rate} Hz")
        print(f"   实际采样率: {actual_rate:.2f} Hz")
        print(f"   误差百分比: {stats['error_percentage']:.2f} %")
        print(f"   误差容忍度: {error_tolerance} %")
        
        print(f"\n📈 数据收集详情:")
        print(f"   总心电包数: {stats['total_packets']}")
        print(f"   总心电点数: {stats['total_ecg_points']}")
        print(f"   收集时长: {stats['collection_duration']:.2f} 秒")
        print(f"   期望包数: {stats['expected_packets']:.1f}")
        
        print(f"\n📉 包序号分析:")
        print(f"   第一个包序号: {stats['first_packet_seq']}")
        print(f"   最后一个包序号: {stats['last_packet_seq']}")
        print(f"   丢包数: {stats['packet_loss']}")
        
        if stats['seq_gaps']:
            print(f"   序号间隙位置:")
            for gap in stats['seq_gaps'][:5]:  # 只显示前5个间隙
                print(f"     位置 {gap[0]}: {gap[1]} -> {gap[2]}")
            if len(stats['seq_gaps']) > 5:
                print(f"     ... 还有 {len(stats['seq_gaps']) - 5} 个间隙")
        
        print(f"\n📋 结论:")
        if stats['error_percentage'] < error_tolerance:
            print(f"   ✅ 测试通过！")
            print(f"       实际采样率 ({actual_rate:.2f} Hz) 接近目标值 ({target_rate} Hz)")
            print(f"       误差在可接受范围内 ({stats['error_percentage']:.2f}% < {error_tolerance}%)")
        else:
            print(f"   ❌ 测试失败！")
            print(f"       实际采样率 ({actual_rate:.2f} Hz) 与目标值 ({target_rate} Hz) 差异较大")
            print(f"       误差超出可接受范围 ({stats['error_percentage']:.2f}% > {error_tolerance}%)")
        
        print("="*60)
    
    def save_test_data(self, target_rate: int, actual_rate: float, stats: Dict[str, Any]):
        """保存测试数据到文件"""
        save_raw_data = self.test_config.get('save_raw_data', True)
        
        try:
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"ecg_sample_rate_test_{target_rate}hz_{timestamp}.json"
            
            # 准备保存的数据
            save_data = {
                'test_info': {
                    'target_sample_rate': target_rate,
                    'actual_sample_rate': actual_rate,
                    'test_time': timestamp,
                    'device_address': self.device_address,
                    'collection_duration': self.test_config.get('collection_duration', 300),
                    'sample_rate_command': self.sample_rate_command,
                    'switch_to_ecg_command': self.switch_to_ecg_mode,
                    'connection_retries': self.max_reconnect,
                    'connection_timeout': self.connection_timeout
                },
                'statistics': stats,
                'ecg_data_summary': {
                    'total_packets': len(self.ecg_data),
                    'sample_timestamps': [t[0] for t in self.ecg_data],
                    'packet_sequences': [t[1] for t in self.ecg_data]
                },
                'config_reference': {
                    'config_file': self.config_path,
                    'service_uuid': self.service_uuid,
                    'write_char_uuid': self.write_char_uuid,
                    'notify_char_uuid': self.notify_char_uuid
                }
            }
            
            # 保存到JSON文件
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, indent=2, default=str)
            
            print(f"   ✅ 测试数据已保存到: {filename}")
            
            # 如果配置允许，保存原始心电数据
            if save_raw_data and len(self.ecg_data) > 0:
                raw_filename = f"ecg_raw_data_{target_rate}hz_{timestamp}.bin"
                with open(raw_filename, 'wb') as f:
                    for _, _, ecg_bytes in self.ecg_data:
                        f.write(ecg_bytes)
                print(f"   ✅ 原始心电数据已保存到: {raw_filename}")
            
        except Exception as e:
            print(f"   ⚠️  保存测试数据失败: {e}")
    
    async def run_test(self):
        """运行测试"""
        print("="*60)
        print("心电衣ECG采样率测试工具")
        print("="*60)
        print("从配置文件读取的采样率指令:")
        
        for rate, command in self.sample_rate_commands.items():
            print(f"  {rate:3d}Hz - 指令: {command}")
        
        print("\n📋 运行时配置:")
        print(f"  连接超时: {self.connection_timeout} 秒")
        print(f"  最大重连次数: {self.max_reconnect}")
        print(f"  日志级别: {self.config_data['runtime']['log_level']}")
        print("="*60)
        
        # 选择要测试的采样率
        print(f"\n请选择要测试的采样率:")
        
        rates = list(self.sample_rate_commands.keys())
        for i, rate in enumerate(rates, 1):
            print(f"  {i}. {rate} Hz")
        print(f"  {len(rates)+1}. 全部测试")
        
        choice = input(f"\n请选择 (1-{len(rates)+1}): ").strip()
        
        try:
            choice_num = int(choice)
            if 1 <= choice_num <= len(rates):
                sample_rates = [rates[choice_num-1]]
            elif choice_num == len(rates) + 1:
                sample_rates = rates
            else:
                print(f"❌ 无效选择")
                return
        except ValueError:
            print(f"❌ 请输入数字")
            return
        
        # 确认信息
        print(f"\n" + "="*60)
        print("测试配置确认:")
        print(f"  配置文件: {self.config_path}")
        print(f"  设备地址: {self.default_device_address} (使用config.yaml中的original_mac_address)")
        print(f"  采样率: {sample_rates} Hz")
        duration = self.test_config.get('collection_duration', 300)
        print(f"  测试时长: {duration} 秒 ({duration//60}分钟)")
        print(f"  误差容忍度: {self.test_config.get('error_tolerance', 5)}%")
        print(f"  连接超时: {self.connection_timeout} 秒")
        print(f"  最大重连次数: {self.max_reconnect}")
        print("="*60)
        
        confirm = input("\n是否开始测试? (y/n): ").strip().lower()
        if confirm != 'y':
            print(f"测试取消")
            return
        
        # 运行测试
        all_success = True
        for sample_rate in sample_rates:
            success = await self.run_test_for_sample_rate(sample_rate, self.default_device_address)
            if not success:
                all_success = False
            
            # 如果不是最后一个测试，等待一下
            if sample_rate != sample_rates[-1]:
                reconnect_delay = self.test_config.get('reconnect_delay', 1)
                print(f"\n⏳ 等待{reconnect_delay}秒后开始下一个测试...")
                await asyncio.sleep(reconnect_delay)
        
        # 总体结果
        print(f"\n" + "="*60)
        if all_success:
            print("✅ 所有采样率测试完成！")
        else:
            print("⚠️  部分测试失败")
        print("="*60)

async def main():
    """主函数"""
    print("心电衣ECG采样率测试工具")
    print("版本: 2.2 (支持连接重试机制)")
    print()
    print("测试方法:")
    print("  1. 使用config.yaml中的original_mac_address连接设备")
    print("  2. 支持连接失败重试（根据runtime.max_reconnect配置）")
    print("  3. 从config.yaml读取ECG采样率指令并设置")
    print("  4. 切换到心电模式")
    print("  5. 收集心电数据")
    print("  6. 计算实际采样率: 心电数据条数 × 100 ÷ 时间差(秒)")
    print()
    
    # 创建测试器
    try:
        tester = ECGSampleRateTester("config.yaml")
        
        # 运行测试
        await tester.run_test()
        
    except KeyboardInterrupt:
        print(f"\n\n测试被用户中断")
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