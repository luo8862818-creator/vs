import asyncio
import struct
import time
import yaml
import logging
from bleak import BleakClient, BleakScanner
from typing import Optional, List, Tuple
from dataclasses import dataclass

@dataclass
class DataRecord:
    """数据记录类"""
    timestamp: float
    raw_data: bytes  # 原始数据
    temperature: float
    humidity: int
    battery_voltage: float
    battery_percent: int

class ECGClothingMonitor:
    def __init__(self, config_path: str = "config.yaml"):
        """初始化监测器"""
        self.config_path = config_path
        self.client: Optional[BleakClient] = None
        self.is_connected = False
        self.data_count = 0
        self.data_records: List[DataRecord] = []  # 存储所有数据记录
        self.last_receive_time: Optional[float] = None  # 上次接收时间
        
        # 先设置基础日志
        self.logger = logging.getLogger(__name__)
        
        # 然后加载配置
        self.load_config(config_path)
        
    def load_config(self, config_path: str):
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # 解析配置
            device_cfg = config_data['device']
            self.mac_address = device_cfg['mac_address'].upper()
            self.service_uuid = device_cfg['service_uuid'].lower()
            self.write_char_uuid = device_cfg['write_char_uuid'].lower()
            self.notify_char_uuid = device_cfg['notify_char_uuid'].lower()
            
            # 解析指令
            self.set_period_cmd = bytes.fromhex(
                config_data['commands']['set_period_3s']
            )
            
            # 数据格式配置 - 注意：现在使用 data_formats（带s）
            self.data_formats = config_data['data_formats']
            # 温湿度数据格式
            self.data_format = self.data_formats['temperature_humidity']
            
            # 测试配置
            test_config = config_data.get('test', {})
            self.test_duration = test_config.get('temperature_humidity', {}).get('duration', 60)
            self.expected_interval = test_config.get('temperature_humidity', {}).get('expected_interval', 3.0)
            self.interval_tolerance = test_config.get('temperature_humidity', {}).get('interval_tolerance', 0.5)
            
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
    
    def parse_temperature_humidity(self, data: bytes) -> Optional[Tuple[float, int, float, int]]:
        """解析温湿度数据
        
        返回: (温度, 湿度, 电压, 电量百分比)
        """
        if len(data) < 7:
            self.logger.warning(f"数据长度不足: {len(data)} bytes")
            return None
        
        try:
            # 检查数据类型是否为0x03
            data_type = data[self.data_format['data_type_offset']]
            if data_type != self.data_format['data_type']:
                self.logger.debug(f"非温湿度数据类型: 0x{data_type:02x}")
                return None
            
            # 移除长度匹配检查
            # data_len = data[self.data_format['length_offset']]
            # if data_len != len(data) - 2:
            #     self.logger.warning(f"数据长度不匹配: 声明{data_len}字节, 实际{len(data)-2}字节")
            
            # 解析温度
            temp_raw = struct.unpack('>h', data[
                self.data_format['temp_offset']:self.data_format['temp_offset']+2
            ])[0]  # 大端，int16
            temperature = temp_raw / 100.0
            
            # 解析湿度
            humidity = data[self.data_format['humidity_offset']]
            
            # 解析电量
            battery_raw = data[self.data_format['battery_raw_offset']]
            battery_voltage = battery_raw / 100.0 + 1
            
            # 解析电量百分比
            battery_percent_raw = data[self.data_format['battery_percent_offset']]
            battery_percent = battery_percent_raw * 10
            
            return temperature, humidity, battery_voltage, battery_percent
            
        except Exception as e:
            self.logger.error(f"解析数据失败: {e}")
            return None
    
    def notification_handler(self, sender: int, data: bytes):
        """通知处理回调函数"""
        try:
            current_time = time.time()
            self.logger.debug(f"收到通知: {data.hex()}")
            
            # 解析数据
            parsed_data = self.parse_temperature_humidity(data)
            if parsed_data is None:
                return
            
            temperature, humidity, battery_voltage, battery_percent = parsed_data
            
            # 计算时间间隔
            interval = None
            if self.last_receive_time is not None:
                interval = current_time - self.last_receive_time
            
            # 更新上次接收时间
            self.last_receive_time = current_time
            
            # 创建记录
            record = DataRecord(
                timestamp=current_time,
                raw_data=data,  # 保存原始数据
                temperature=temperature,
                humidity=humidity,
                battery_voltage=battery_voltage,
                battery_percent=battery_percent
            )
            self.data_records.append(record)
            self.data_count += 1
            
            # 输出结果
            timestamp_str = time.strftime('%H:%M:%S')
            print(f"\n[{timestamp_str}] 第{self.data_count}条温湿度数据:")
            print(f"  原始数据: {data.hex()}")
            print(f"  温度: {temperature:.2f}℃")
            print(f"  湿度: {humidity}%")
            print(f"  电压: {battery_voltage:.2f}V")
            print(f"  电量: {battery_percent}%")
            
            if interval is not None:
                print(f"  接收间隔: {interval:.3f}秒")
                # 检查间隔是否符合预期
                if abs(interval - self.expected_interval) > self.interval_tolerance:
                    print(f"  ⚠️  警告: 间隔偏差较大！期望{self.expected_interval}秒，实际{interval:.3f}秒")
            print("  " + "-" * 30)
            
        except Exception as e:
            self.logger.error(f"处理通知失败: {e}")
    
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
    
    def analyze_test_results(self):
        """分析测试结果"""
        if len(self.data_records) < 2:
            print("\n⚠️  警告: 接收到的数据不足，无法分析间隔")
            return
        
        print("\n" + "="*60)
        print("温湿度采集周期测试结果分析")
        print("="*60)
        
        # 统计基本信息
        print(f"\n📊 测试统计:")
        print(f"  测试时长: {self.test_duration}秒")
        print(f"  期望采集间隔: {self.expected_interval}秒")
        print(f"  接收数据总数: {self.data_count}条")
        expected_count = self.test_duration // self.expected_interval
        print(f"  期望接收数量: {expected_count}条")
        
        # 计算时间间隔
        intervals = []
        for i in range(1, len(self.data_records)):
            interval = self.data_records[i].timestamp - self.data_records[i-1].timestamp
            intervals.append(interval)
        
        if intervals:
            avg_interval = sum(intervals) / len(intervals)
            min_interval = min(intervals)
            max_interval = max(intervals)
            
            print(f"\n⏱️  时间间隔分析:")
            print(f"  平均间隔: {avg_interval:.3f}秒")
            print(f"  最小间隔: {min_interval:.3f}秒")
            print(f"  最大间隔: {max_interval:.3f}秒")
            print(f"  间隔数量: {len(intervals)}个")
            
            # 检查是否符合3秒间隔
            print(f"\n✅ 间隔检查 (容忍度: ±{self.interval_tolerance}秒):")
            within_tolerance = 0
            for i, interval in enumerate(intervals):
                if abs(interval - self.expected_interval) <= self.interval_tolerance:
                    within_tolerance += 1
                else:
                    print(f"  第{i+1}个间隔: {interval:.3f}秒 ❌")
            
            print(f"\n  符合期望间隔: {within_tolerance}/{len(intervals)}")
            accuracy = (within_tolerance / len(intervals)) * 100
            print(f"  准确率: {accuracy:.1f}%")
            
            # 总体评价
            print(f"\n📈 测试结果评价:")
            if accuracy >= 90:
                print("  ✅ 优秀: 温湿度采集周期功能正常")
            elif accuracy >= 70:
                print("  ⚠️  良好: 采集周期基本正常，但有波动")
            else:
                print("  ❌ 需改进: 采集周期不稳定或不符合预期")
            
            # 显示所有接收的原始数据
            print(f"\n📋 接收到的原始数据:")
            for i, record in enumerate(self.data_records):
                timestamp_str = time.strftime('%H:%M:%S', time.localtime(record.timestamp))
                print(f"  第{i+1}条 [{timestamp_str}]: {record.raw_data.hex()}")
            
            # 显示所有间隔
            print(f"\n📋 详细间隔数据:")
            for i, interval in enumerate(intervals):
                status = "✅" if abs(interval - self.expected_interval) <= self.interval_tolerance else "❌"
                print(f"  间隔{i+1}: {interval:.3f}秒 {status}")
    
    async def run_test(self):
        """运行测试"""
        try:
            # 连接设备
            if not await self.connect_device():
                self.logger.error("无法连接到设备，程序退出")
                return False
            
            # 设置通知
            if not await self.setup_notifications():
                self.logger.error("设置通知失败")
                return False
            
            # 发送设置周期指令
            self.logger.info("发送温湿度采集周期设置指令...")
            if not await self.send_command(self.set_period_cmd):
                self.logger.error("发送指令失败")
                return False
            
            print("\n" + "="*60)
            print("温湿度采集周期测试开始")
            print(f"设备: {self.mac_address}")
            print(f"期望采集间隔: {self.expected_interval}秒")
            print(f"测试时长: {self.test_duration}秒")
            print(f"开始时间: {time.strftime('%H:%M:%S')}")
            print("="*60 + "\n")
            
            self.logger.info("开始监听温湿度数据...")
            
            # 开始测试计时
            test_start_time = time.time()
            elapsed_time = 0
            
            # 监控数据
            try:
                while elapsed_time < self.test_duration:
                    # 显示倒计时
                    remaining = self.test_duration - elapsed_time
                    if remaining % 10 == 0 and remaining > 0:  # 每10秒显示一次
                        print(f"\n⏰ 剩余测试时间: {remaining:.0f}秒")
                    
                    await asyncio.sleep(1)
                    elapsed_time = time.time() - test_start_time
                    
                    # 检查连接状态
                    if not self.client.is_connected:
                        self.logger.warning("设备连接断开")
                        break
                        
            except asyncio.CancelledError:
                self.logger.info("测试被取消")
            
            finally:
                print(f"\n测试结束时间: {time.strftime('%H:%M:%S')}")
                print(f"实际测试时长: {elapsed_time:.1f}秒")
                
                # 分析测试结果
                self.analyze_test_results()
                
                return True
                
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
        
        # 运行测试
        success = asyncio.run(monitor.run_test())
        
        if success:
            print("\n✅ 测试完成！")
        else:
            print("\n❌ 测试失败！")
        
    except RuntimeError as e:
        print(f"配置错误: {e}")
    except Exception as e:
        print(f"程序运行失败: {e}")

if __name__ == "__main__":
    main()