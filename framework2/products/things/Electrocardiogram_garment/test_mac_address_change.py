#!/usr/bin/env python3
"""
心电衣MAC地址更改功能测试工具
测试步骤：
1. 使用原始MAC地址(D7:D8:00:C1:01:00)连接设备
2. 发送MAC地址更改指令(000FD7D800688600)
3. 保持连接，直接连接到复位服务发送复位指令(04000400000000)，发送前先打开侦听
4. 等待设备复位完成
5. 尝试使用新MAC地址(D7:D8:00:68:86:00)连接设备
6. 验证新MAC地址是否生效
7. 测试完成后将MAC地址改回原始值
"""

import asyncio
import time
import yaml
from bleak import BleakClient, BleakScanner
from typing import Optional, Dict, Any
import logging

class MACAddressChanger:
    """MAC地址更改测试器"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config_data: Dict[str, Any] = {}
        self.normal_client: Optional[BleakClient] = None
        self.reset_client: Optional[BleakClient] = None
        self.is_reset_listening = False
        self.reset_notification_received = False
        self.test_results = []
        
        # 加载配置文件
        self.load_config()
        
        # 设置日志
        self.setup_logging()
    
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
            self.commands_config = self.config_data['commands']
            self.test_config = self.config_data['test']['mac_address_change']
            self.runtime_config = self.config_data['runtime']
            
            # 获取MAC地址
            self.original_mac = self.device_config['original_mac_address'].upper()
            self.target_mac = self.device_config['target_mac_address'].upper()
            
            # 获取指令
            self.change_mac_cmd = bytes.fromhex(
                self.commands_config['change_mac_address']
            )
            self.restore_mac_cmd = bytes.fromhex(
                self.commands_config['restore_mac_address']
            )
            self.reset_cmd = bytes.fromhex(
                self.commands_config['reset_device']
            )
            
            # 获取UUID
            self.normal_service_uuid = self.device_config['service_uuid'].lower()
            self.normal_write_char_uuid = self.device_config['write_char_uuid'].lower()
            self.normal_notify_char_uuid = self.device_config['notify_char_uuid'].lower()
            
            self.reset_service_uuid = self.device_config['reset_service_uuid'].lower()
            self.reset_write_char_uuid = self.device_config['reset_write_char_uuid'].lower()
            self.reset_notify_char_uuid = self.device_config['reset_notify_char_uuid'].lower()
            
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            raise
    
    async def connect_with_retry(self, mac_address: str, description: str) -> Optional[BleakClient]:
        """带重试的连接设备"""
        timeout = self.runtime_config['timeout']
        max_reconnect = self.runtime_config['max_reconnect']
        
        print(f"\n🔗 尝试{description} {mac_address}")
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
                client = BleakClient(device)
                await client.connect(timeout=timeout)
                print("✅ 连接成功")
                return client
                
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
        
        print(f"\n❌ 经过 {max_reconnect} 次尝试仍无法连接到设备 {mac_address}")
        return None
    
    async def connect_normal_service(self, mac_address: str) -> bool:
        """连接正常服务并检查特征"""
        print(f"\n🔗 连接正常服务: {mac_address}")
        print(f"   服务UUID: {self.normal_service_uuid}")
        print(f"   写特征UUID: {self.normal_write_char_uuid}")
        
        self.normal_client = await self.connect_with_retry(mac_address, "连接正常服务")
        
        if self.normal_client is None:
            return False
        
        # 检查正常服务和特征
        try:
            services = await self.normal_client.get_services()
            normal_service_found = False
            
            for service in services:
                if service.uuid.lower() == self.normal_service_uuid:
                    normal_service_found = True
                    print(f"✅ 找到正常服务")
                    
                    # 检查写特征
                    write_char_found = False
                    
                    for char in service.characteristics:
                        if char.uuid.lower() == self.normal_write_char_uuid:
                            write_char_found = True
                            print(f"✅ 找到正常写特征")
                            break
                    
                    if not write_char_found:
                        print(f"❌ 未找到正常写特征: {self.normal_write_char_uuid}")
                        return False
                    
                    break
            
            if not normal_service_found:
                print(f"❌ 未找到正常服务: {self.normal_service_uuid}")
                return False
            
            print("✅ 正常服务连接和验证成功")
            return True
            
        except Exception as e:
            print(f"❌ 检查正常服务特征失败: {e}")
            return False
    
    async def send_mac_command(self, command: bytes, description: str) -> bool:
        """发送MAC地址更改/恢复指令"""
        try:
            print(f"\n📤 发送指令: {description}")
            print(f"   指令内容: {command.hex()}")
            print(f"   写特征: {self.normal_write_char_uuid}")
            
            if self.normal_client is None or not self.normal_client.is_connected:
                print(f"❌ 正常服务未连接")
                return False
            
            await self.normal_client.write_gatt_char(
                self.normal_write_char_uuid,
                command,
                response=True
            )
            
            print("✅ 指令发送成功")
            print(f"⚠️  保持连接，准备发送复位指令...")
            return True
                
        except Exception as e:
            print(f"❌ 发送指令失败: {e}")
            return False
    
    async def connect_reset_service(self) -> bool:
        """连接到复位服务（不重新扫描，使用已有连接）"""
        print(f"\n🔄 连接到复位服务（使用当前连接）")
        print(f"   复位服务UUID: {self.reset_service_uuid}")
        print(f"   复位写特征UUID: {self.reset_write_char_uuid}")
        print(f"   复位通知特征UUID: {self.reset_notify_char_uuid}")
        
        try:
            # 检查复位服务
            services = await self.normal_client.get_services()
            reset_service_found = False
            
            for service in services:
                if service.uuid.lower() == self.reset_service_uuid:
                    reset_service_found = True
                    print(f"✅ 找到复位服务")
                    
                    # 检查复位特征
                    write_char_found = False
                    notify_char_found = False
                    
                    for char in service.characteristics:
                        if char.uuid.lower() == self.reset_write_char_uuid:
                            write_char_found = True
                            print(f"✅ 找到复位写特征")
                        elif char.uuid.lower() == self.reset_notify_char_uuid:
                            notify_char_found = True
                            print(f"✅ 找到复位通知特征")
                    
                    if not write_char_found:
                        print(f"❌ 未找到复位写特征: {self.reset_write_char_uuid}")
                        return False
                    
                    if not notify_char_found:
                        print(f"❌ 未找到复位通知特征: {self.reset_notify_char_uuid}")
                        print(f"⚠️  注意: 复位指令需要先打开侦听才能生效")
                        return False
                    
                    break
            
            if not reset_service_found:
                print(f"❌ 未找到复位服务: {self.reset_service_uuid}")
                return False
            
            print("✅ 复位服务验证成功")
            return True
            
        except Exception as e:
            print(f"❌ 检查复位服务失败: {e}")
            return False
    
    def reset_notification_handler(self, sender, data):
        """复位通知处理器"""
        print(f"\n📡 [复位通知] 收到数据: {data.hex()}")
        print(f"   长度: {len(data)} 字节")
        print(f"   发送者: {sender}")
        self.reset_notification_received = True
    
    async def setup_reset_notifications(self) -> bool:
        """设置复位通知（必须先打开侦听）"""
        try:
            print(f"\n🔔 启用复位通知（必须先打开侦听才能发送复位指令）")
            print(f"   通知特征: {self.reset_notify_char_uuid}")
            print(f"   ⚠️  重要: 必须先打开侦听，复位指令才能生效")
            
            # 重置通知接收标志
            self.reset_notification_received = False
            
            # 启用通知
            await self.normal_client.start_notify(
                self.reset_notify_char_uuid,
                self.reset_notification_handler
            )
            self.is_reset_listening = True
            
            print("✅ 复位侦听已启用")
            
            # 等待一下，确认通知已建立
            print("⏳ 等待通知建立...")
            await asyncio.sleep(1)
            
            return True
                
        except Exception as e:
            print(f"❌ 启用复位通知失败: {e}")
            return False
    
    async def stop_reset_notifications(self):
        """停止复位通知"""
        try:
            if self.is_reset_listening:
                print("\n🔕 正在关闭复位侦听...")
                await self.normal_client.stop_notify(self.reset_notify_char_uuid)
                self.is_reset_listening = False
                print("✅ 复位侦听已关闭")
        except Exception as e:
            print(f"❌ 关闭复位侦听失败: {e}")
    
    async def send_reset_command(self) -> bool:
        """发送复位指令（必须先打开侦听）"""
        try:
            print(f"\n🔄 发送复位指令")
            print(f"   指令内容: {self.reset_cmd.hex()}")
            print(f"   复位写特征: {self.reset_write_char_uuid}")
            print(f"   ⚠️  注意: 必须已打开复位侦听，复位指令才能生效")
            
            # 检查是否已打开侦听
            if not self.is_reset_listening:
                print(f"❌ 错误: 未打开复位侦听！")
                print(f"   必须先打开 UUID {self.reset_notify_char_uuid} 的侦听")
                return False
            
            # 发送复位指令
            await self.normal_client.write_gatt_char(
                self.reset_write_char_uuid,
                self.reset_cmd,
                response=True
            )
            
            print("✅ 复位指令发送成功")
            print("⚠️  设备正在复位重启，请等待...")
            
            # 等待复位通知
            print("\n⏳ 等待复位响应通知...")
            wait_start = time.time()
            timeout = 5  # 等待5秒
            
            while time.time() - wait_start < timeout:
                if self.reset_notification_received:
                    print("✅ 收到复位响应通知")
                    break
                await asyncio.sleep(0.1)
            
            if not self.reset_notification_received:
                print("⚠️  未收到复位响应通知，但继续执行")
            
            return True
            
        except Exception as e:
            print(f"❌ 发送复位指令失败: {e}")
            return False
    
    async def disconnect_normal_client(self):
        """断开正常连接"""
        if self.normal_client and self.normal_client.is_connected:
            try:
                await self.normal_client.disconnect()
                print(f"✅ 已断开正常服务连接")
                self.normal_client = None
                self.is_reset_listening = False
            except Exception as e:
                print(f"❌ 断开正常连接失败: {e}")
    
    async def wait_for_reset(self, description: str):
        """等待设备复位完成"""
        reset_wait_time = self.test_config['reset_wait_time']
        print(f"\n⏳ {description}，等待时间: {reset_wait_time} 秒...")
        for i in range(reset_wait_time, 0, -1):
            print(f"\r剩余等待时间: {i} 秒", end="", flush=True)
            await asyncio.sleep(1)
        print(f"\r{description}完成，等待时间结束          ")
    
    async def test_connection(self, mac_address: str, test_name: str) -> bool:
        """测试MAC地址连接"""
        print(f"\n" + "="*80)
        print(f"🔍 {test_name}")
        print("="*80)
        
        client = await self.connect_with_retry(mac_address, f"测试{test_name}")
        
        if client is None:
            print(f"❌ {test_name}失败")
            return False
        
        # 验证服务和特征
        try:
            services = await client.get_services()
            normal_service_found = False
            
            for service in services:
                if service.uuid.lower() == self.normal_service_uuid:
                    normal_service_found = True
                    print(f"✅ 找到正常服务")
                    
                    # 检查特征
                    write_char_found = False
                    notify_char_found = False
                    
                    for char in service.characteristics:
                        if char.uuid.lower() == self.normal_write_char_uuid:
                            write_char_found = True
                            print(f"✅ 找到正常写特征")
                        elif char.uuid.lower() == self.normal_notify_char_uuid:
                            notify_char_found = True
                            print(f"✅ 找到正常通知特征")
                    
                    if not write_char_found:
                        print(f"❌ 未找到正常写特征: {self.normal_write_char_uuid}")
                        await client.disconnect()
                        return False
                    
                    if not notify_char_found:
                        print(f"⚠️  未找到正常通知特征，但继续操作")
                    
                    break
            
            if not normal_service_found:
                print(f"❌ 未找到正常服务: {self.normal_service_uuid}")
                await client.disconnect()
                return False
            
            print(f"✅ {test_name}成功")
            await client.disconnect()
            return True
            
        except Exception as e:
            print(f"❌ 检查服务特征失败: {e}")
            try:
                await client.disconnect()
            except:
                pass
            return False
    
    async def change_mac_address(self, mac_address: str, change_cmd: bytes, description: str) -> bool:
        """更改MAC地址（保持连接直接发送复位指令）"""
        print(f"\n" + "="*80)
        print(f"🔄 {description}")
        print("="*80)
        
        # 步骤1: 连接到正常服务
        print(f"\n🔗 步骤1: 连接到正常服务")
        if not await self.connect_normal_service(mac_address):
            return False
        
        # 步骤2: 发送MAC地址更改指令
        print(f"\n📤 步骤2: 发送MAC地址更改指令")
        if not await self.send_mac_command(change_cmd, f"{description}指令"):
            return False
        
        # 步骤3: 连接到复位服务（不重新连接）
        print(f"\n🔄 步骤3: 连接到复位服务（使用当前连接）")
        if not await self.connect_reset_service():
            return False
        
        # 步骤4: 先打开复位侦听（重要！）
        print(f"\n🔔 步骤4: 打开复位侦听（必须先打开侦听）")
        if not await self.setup_reset_notifications():
            return False
        
        # 步骤5: 发送复位指令
        print(f"\n🔄 步骤5: 发送复位指令使更改生效")
        if not await self.send_reset_command():
            return False
        
        # 步骤6: 停止复位通知
        await self.stop_reset_notifications()
        
        # 步骤7: 断开连接
        await self.disconnect_normal_client()
        
        # 步骤8: 等待设备复位完成
        await self.wait_for_reset(f"设备{description}复位")
        
        return True
    
    async def run_mac_change_test(self) -> bool:
        """运行MAC地址更改测试"""
        print("="*80)
        print("📋 第一阶段: MAC地址更改测试")
        print("="*80)
        
        phase_results = []
        
        # 测试1: 原始MAC地址连接
        test1_name = "测试1: 原始MAC地址连接"
        test1_result = await self.test_connection(self.original_mac, test1_name)
        phase_results.append((test1_name, test1_result))
        
        if not test1_result:
            print("❌ 测试1失败，无法继续")
            return False
        
        # 测试2: 更改MAC地址到目标地址
        test2_name = "测试2: 更改MAC地址到目标地址"
        test2_result = await self.change_mac_address(
            self.original_mac,
            self.change_mac_cmd,
            "MAC地址更改"
        )
        phase_results.append((test2_name, test2_result))
        
        if not test2_result:
            print("❌ 测试2失败，无法继续")
            return False
        
        # 测试3: 目标MAC地址连接测试
        test3_name = "测试3: 目标MAC地址连接测试"
        test3_result = await self.test_connection(self.target_mac, test3_name)
        phase_results.append((test3_name, test3_result))
        
        if not test3_result:
            print("❌ 测试3失败")
        
        # 测试4: 原始MAC地址失效测试
        test4_name = "测试4: 原始MAC地址失效测试"
        
        print(f"\n" + "="*80)
        print(test4_name)
        print("="*80)
        
        print(f"\n⚠️  测试原始MAC地址 {self.original_mac} 是否已失效")
        print("   注意: 更改MAC地址后，原始MAC地址应该无法连接")
        
        # 尝试连接原始MAC地址（应该失败）
        test_client = await self.connect_with_retry(
            self.original_mac,
            "测试原始MAC地址是否失效"
        )
        
        if test_client is not None:
            print(f"❌ 原始MAC地址 {self.original_mac} 仍然可以连接！")
            print(f"   这可能意味着MAC地址更改未生效")
            test4_result = False
            
            # 断开连接
            try:
                await test_client.disconnect()
            except:
                pass
        else:
            print(f"✅ 原始MAC地址 {self.original_mac} 已无法连接")
            print(f"   这表明MAC地址更改已生效")
            test4_result = True
        
        phase_results.append((test4_name, test4_result))
        
        # 显示第一阶段结果
        self.display_phase_results("第一阶段: MAC地址更改测试", phase_results)
        
        # 第一阶段是否全部通过
        phase_all_passed = all(result for _, result in phase_results)
        return phase_all_passed
    
    async def run_mac_restore_test(self) -> bool:
        """运行MAC地址恢复测试"""
        if not self.test_config['restore_after_test']:
            print(f"\n⏭️  跳过MAC地址恢复")
            return True
        
        print("\n" + "="*80)
        print("📋 第二阶段: MAC地址恢复测试")
        print("="*80)
        print(f"⚠️  将MAC地址从 {self.target_mac} 恢复为 {self.original_mac}")
        
        phase_results = []
        
        # 测试1: 使用目标MAC地址连接
        test1_name = "测试1: 目标MAC地址连接"
        test1_result = await self.test_connection(self.target_mac, test1_name)
        phase_results.append((test1_name, test1_result))
        
        if not test1_result:
            print("❌ 测试1失败，无法恢复MAC地址")
            return False
        
        # 测试2: 恢复MAC地址到原始值
        test2_name = "测试2: 恢复MAC地址到原始值"
        test2_result = await self.change_mac_address(
            self.target_mac,
            self.restore_mac_cmd,
            "MAC地址恢复"
        )
        phase_results.append((test2_name, test2_result))
        
        if not test2_result:
            print("❌ 测试2失败，无法恢复MAC地址")
            return False
        
        # 测试3: 原始MAC地址重新连接测试
        test3_name = "测试3: 原始MAC地址重新连接测试"
        reconnect_timeout = self.test_config['reconnect_timeout']
        
        print(f"\n⏱️  尝试使用原始MAC地址连接，超时时间: {reconnect_timeout} 秒")
        print(f"   原始MAC地址: {self.original_mac}")
        
        start_time = time.time()
        connected = False
        
        while time.time() - start_time < reconnect_timeout:
            elapsed = time.time() - start_time
            remaining = reconnect_timeout - elapsed
            
            print(f"\r尝试连接中... 已等待: {elapsed:.1f}s / 剩余: {remaining:.1f}s", end="", flush=True)
            
            # 尝试连接
            client = await self.connect_with_retry(
                self.original_mac,
                "连接原始MAC地址"
            )
            
            if client is not None:
                connected = True
                try:
                    await client.disconnect()
                except:
                    pass
                break
            
            # 连接失败，等待1秒后重试
            await asyncio.sleep(1)
        
        print()  # 换行
        
        if not connected:
            print(f"❌ 在 {reconnect_timeout} 秒内无法连接到原始MAC地址 {self.original_mac}")
            test3_result = False
        else:
            print(f"✅ 原始MAC地址 {self.original_mac} 重新连接成功")
            test3_result = True
        
        phase_results.append((test3_name, test3_result))
        
        # 测试4: 目标MAC地址失效测试
        test4_name = "测试4: 目标MAC地址失效测试"
        
        if self.test_config['final_test_original']:
            print(f"\n⚠️  测试目标MAC地址 {self.target_mac} 是否已失效")
            
            # 尝试连接目标MAC地址（应该失败）
            test_client = await self.connect_with_retry(
                self.target_mac,
                "测试目标MAC地址是否失效"
            )
            
            if test_client is not None:
                print(f"❌ 目标MAC地址 {self.target_mac} 仍然可以连接！")
                print(f"   这可能意味着MAC地址恢复未生效")
                test4_result = False
                
                # 断开连接
                try:
                    await test_client.disconnect()
                except:
                    pass
            else:
                print(f"✅ 目标MAC地址 {self.target_mac} 已无法连接")
                print(f"   这表明MAC地址恢复已生效")
                test4_result = True
        else:
            print(f"⏭️  跳过目标MAC地址失效测试")
            test4_result = True
        
        phase_results.append((test4_name, test4_result))
        
        # 显示第二阶段结果
        self.display_phase_results("第二阶段: MAC地址恢复测试", phase_results)
        
        # 第二阶段是否全部通过
        phase_all_passed = all(result for _, result in phase_results)
        return phase_all_passed
    
    def display_phase_results(self, phase_name: str, results):
        """显示阶段测试结果"""
        print(f"\n" + "="*80)
        print(f"📊 {phase_name} 结果")
        print("="*80)
        
        for i, (name, result) in enumerate(results, 1):
            status = "✅ 通过" if result else "❌ 失败"
            print(f"  {i}. {name}: {status}")
        
        passed_count = sum(1 for _, result in results if result)
        total_count = len(results)
        
        print(f"\n统计: 通过 {passed_count}/{total_count}")
        print("="*80)
    
    async def run_test(self) -> bool:
        """运行完整的MAC地址更改和恢复测试"""
        print("="*80)
        print("心电衣MAC地址更改和恢复功能测试")
        print("="*80)
        print("测试流程:")
        print("  第一阶段: MAC地址更改测试")
        print("    1. 测试原始MAC地址连接")
        print("    2. 连接到正常服务")
        print("    3. 发送MAC地址更改指令")
        print("    4. 保持连接，直接连接到复位服务")
        print("    5. 先打开复位侦听（UUID: 00002760-08c2-11e1-9073-0e8ac72e0002）")
        print("    6. 发送复位指令使更改生效")
        print("    7. 测试新MAC地址连接")
        print("    8. 验证原始MAC地址是否失效")
        print("")
        print("  第二阶段: MAC地址恢复测试")
        print("    9. 测试目标MAC地址连接")
        print("    10. 连接到正常服务")
        print("    11. 发送MAC地址恢复指令")
        print("    12. 保持连接，直接连接到复位服务")
        print("    13. 先打开复位侦听（UUID: 00002760-08c2-11e1-9073-0e8ac72e0002）")
        print("    14. 发送复位指令使恢复生效")
        print("    15. 测试原始MAC地址重新连接")
        print("    16. 验证目标MAC地址是否失效")
        print("="*80)
        
        print("\n📋 测试配置:")
        print(f"  原始MAC地址: {self.original_mac}")
        print(f"  目标MAC地址: {self.target_mac}")
        print(f"  更改指令: {self.change_mac_cmd.hex()}")
        print(f"  恢复指令: {self.restore_mac_cmd.hex()}")
        print(f"  复位指令: {self.reset_cmd.hex()}")
        print(f"  正常服务UUID: {self.normal_service_uuid}")
        print(f"  正常写特征UUID: {self.normal_write_char_uuid}")
        print(f"  复位服务UUID: {self.reset_service_uuid}")
        print(f"  复位写特征UUID: {self.reset_write_char_uuid}")
        print(f"  复位通知特征UUID: {self.reset_notify_char_uuid} ⚠️ 必须先打开侦听")
        print(f"  复位后等待: {self.test_config['reset_wait_time']} 秒")
        print(f"  恢复MAC地址: {'是' if self.test_config['restore_after_test'] else '否'}")
        print("="*80)
        
        # 确认测试
        print("\n⚠️  警告: 此测试将更改设备的MAC地址")
        print(f"   设备将重启两次")
        print(f"   测试完成后会将MAC地址恢复为原始值")
        print(f"\n⚠️  重要: 复位指令需要先打开侦听（UUID: {self.reset_notify_char_uuid}）才能生效")
        
        confirm = input("\n是否继续? (输入 'YES' 确认): ").strip()
        if confirm != "YES":
            print("测试已取消")
            return False
        
        all_results = []
        
        try:
            # 第一阶段: MAC地址更改测试
            phase1_result = await self.run_mac_change_test()
            all_results.append(("第一阶段: MAC地址更改测试", phase1_result))
            
            # 第二阶段: MAC地址恢复测试
            phase2_result = await self.run_mac_restore_test()
            all_results.append(("第二阶段: MAC地址恢复测试", phase2_result))
            
            # 显示最终总结
            self.display_final_summary(all_results)
            
            # 总体结果
            all_passed = all(result for _, result in all_results)
            return all_passed
            
        except Exception as e:
            print(f"❌ 测试过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return False
            
        finally:
            # 清理资源
            print("\n" + "="*50)
            print("测试结束，清理资源...")
            print("="*50)
            
            await self.disconnect_normal_client()
            
            print("✅ 资源清理完成")
    
    def display_final_summary(self, all_results):
        """显示最终测试总结"""
        print("\n" + "="*80)
        print("🎯 MAC地址更改和恢复功能测试最终总结")
        print("="*80)
        
        print("\n各阶段测试结果:")
        for phase_name, result in all_results:
            status = "✅ 通过" if result else "❌ 失败"
            print(f"  {phase_name}: {status}")
        
        # 统计
        total_phases = len(all_results)
        passed_phases = sum(1 for _, result in all_results if result)
        
        print(f"\n阶段统计: 通过 {passed_phases}/{total_phases}")
        
        # 显示最终MAC地址状态
        print(f"\n📋 最终MAC地址状态:")
        print(f"  原始MAC地址: {self.original_mac}")
        print(f"  目标MAC地址: {self.target_mac}")
        
        if self.test_config['restore_after_test']:
            print(f"  设备当前应使用: {self.original_mac}")
            print(f"  ✅ MAC地址已恢复为原始值")
        else:
            print(f"  设备当前应使用: {self.target_mac}")
            print(f"  ⚠️  MAC地址未恢复，仍为目标值")
        
        # 显示执行要点
        print(f"\n📝 执行要点:")
        print(f"  1. MAC地址更改和复位指令在同一连接中完成")
        print(f"  2. 先发送MAC地址更改指令")
        print(f"  3. 然后连接到复位服务（不重新连接）")
        print(f"  4. 必须先打开侦听: {self.reset_notify_char_uuid}")
        print(f"  5. 然后才能发送复位指令")
        
        if passed_phases == total_phases:
            print("\n🎉 所有测试通过！")
            print(f"✅ MAC地址更改和恢复功能正常")
            print(f"✅ 复位指令侦听流程正常")
        else:
            print(f"\n⚠️  有 {total_phases - passed_phases} 个阶段测试失败")
            print(f"❌ MAC地址更改和恢复功能存在问题")
        
        print("="*80)

async def main():
    """主函数"""
    print("心电衣MAC地址更改和恢复功能测试工具")
    print("版本: 2.2 (保持连接发送复位指令)")
    print()
    
    print("重要说明:")
    print("  1. 此测试将更改设备的MAC地址")
    print("  2. 设备将重启两次")
    print("  3. 测试完成后会将MAC地址恢复为原始值")
    print("  4. MAC地址更改和复位指令在同一连接中完成")
    print("  5. 复位指令必须先打开侦听才能生效")
    print()
    
    # 创建测试器
    try:
        tester = MACAddressChanger("config.yaml")
        
        # 运行测试
        success = await tester.run_test()
        
        print("\n" + "="*80)
        if success:
            print("🎉 MAC地址更改和恢复测试成功完成！")
            
            if tester.test_config['restore_after_test']:
                print(f"✅ 设备已恢复使用原始MAC地址: {tester.original_mac}")
                print(f"⚠️  请使用原始MAC地址连接设备")
            else:
                print(f"✅ 设备现在使用目标MAC地址: {tester.target_mac}")
                print(f"⚠️  请使用目标MAC地址连接设备")
            
            print(f"\n✅ 保持连接发送复位指令流程执行正常")
            print(f"   MAC地址更改和复位指令在同一连接中完成")
            print(f"   每次复位前都正确打开了 UUID {tester.reset_notify_char_uuid} 的侦听")
        else:
            print("❌ MAC地址更改和恢复测试失败")
            print("⚠️  请检查设备状态和配置")
            print(f"⚠️  特别注意复位指令需要先打开侦听: {tester.reset_notify_char_uuid}")
        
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
