#!/usr/bin/env python3
"""
心电衣休眠功能测试工具
测试步骤：
1. 等待用户摇晃唤醒设备
2. 检测到设备开始广播后，开始2分钟计时（考虑误差）
3. 持续搜索广播2分钟（考虑误差）
4. 2分钟后停止搜索，查看是否能搜索到设备
5. 如果搜不到，说明设备已进入休眠
"""

import asyncio
import time
import yaml
from bleak import BleakScanner
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import logging

@dataclass
class DeviceAdvertisement:
    """设备广告数据"""
    address: str
    name: Optional[str]
    rssi: int
    timestamp: float

class SleepFunctionTesterSimple:
    """休眠功能测试器（简化版）"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config_data: Dict[str, Any] = {}
        self.scanner: Optional[BleakScanner] = None
        self.is_scanning = False
        
        # 广告数据存储
        self.advertisements: List[DeviceAdvertisement] = []
        self.device_last_seen: Dict[str, float] = {}
        self.target_device_found = False
        self.device_awake = False
        self.awake_start_time: Optional[float] = None
        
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
            self.test_config = self.config_data.get('test', {}).get('sleep_function', {})
            
            # 获取MAC地址
            self.target_mac = self.device_config['original_mac_address'].upper()
            
            # 如果没有专门的休眠测试配置，使用默认值
            if not self.test_config:
                self.test_config = {
                    'broadcast_duration': 120,  # 2分钟广播时长
                    'wait_wakeup_time': 60,     # 等待唤醒时间
                    'min_ads_for_awake': 2,     # 判定为唤醒的最小广告数
                    'search_after_broadcast': 10,  # 广播结束后搜索时间
                    'sleep_tolerance': 5,       # 休眠计时误差容忍度（秒）
                }
            
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            self.setup_default_config()
    
    def setup_default_config(self):
        """设置默认配置"""
        self.target_mac = "D7:D8:00:C1:01:00"
        self.test_config = {
            'broadcast_duration': 120,
            'wait_wakeup_time': 60,
            'min_ads_for_awake': 2,
            'search_after_broadcast': 10,
            'sleep_tolerance': 5,  # 默认5秒误差容忍度
        }
    
    def advertisement_handler(self, device, advertisement_data):
        """广告数据处理器"""
        try:
            # 记录广告数据
            adv = DeviceAdvertisement(
                address=device.address,
                name=advertisement_data.local_name,
                rssi=advertisement_data.rssi,
                timestamp=time.time()
            )
            
            self.advertisements.append(adv)
            
            # 更新设备最后被看到的时间
            current_time = time.time()
            self.device_last_seen[device.address] = current_time
            
            # 检查是否是目标设备
            if device.address.upper() == self.target_mac:
                if not self.target_device_found:
                    self.target_device_found = True
                    print(f"\n🎯 发现目标设备: {self.target_mac}")
                
                # 如果是第一次发现或者设备刚从休眠中唤醒
                if not self.device_awake:
                    self.device_awake = True
                    self.awake_start_time = current_time
                    print(f"\n🔔 设备已唤醒！开始计时")
                    print(f"   唤醒时间: {datetime.fromtimestamp(current_time).strftime('%H:%M:%S')}")
                
                # 显示简化的广告信息
                target_ads_count = len([a for a in self.advertisements if a.address.upper() == self.target_mac])
                if target_ads_count <= 3:  # 只显示前3次广告
                    print(f"   📡 收到广播 #{target_ads_count}, RSSI: {adv.rssi} dBm")
                
        except Exception as e:
            self.logger.error(f"处理广告数据失败: {e}")
    
    async def wait_for_device_wakeup(self) -> bool:
        """等待设备被摇晃唤醒"""
        wait_time = self.test_config.get('wait_wakeup_time', 60)
        min_ads = self.test_config.get('min_ads_for_awake', 2)
        
        print(f"\n" + "="*60)
        print("⏳ 等待设备被摇晃唤醒")
        print("="*60)
        print(f"   目标设备: {self.target_mac}")
        print(f"   等待时间: {wait_time} 秒")
        print(f"   请摇晃设备使其唤醒...")
        print("="*60)
        
        # 重置状态
        self.advertisements.clear()
        self.device_last_seen.clear()
        self.target_device_found = False
        self.device_awake = False
        self.awake_start_time = None
        
        try:
            self.scanner = BleakScanner(
                detection_callback=self.advertisement_handler
            )
            
            # 开始扫描
            await self.scanner.start()
            self.is_scanning = True
            
            start_time = time.time()
            
            print(f"\n🔍 开始扫描，等待设备唤醒...")
            
            while time.time() - start_time < wait_time:
                elapsed = time.time() - start_time
                remaining = wait_time - elapsed
                
                # 检查是否已收到足够多的广告
                target_ads_count = len([a for a in self.advertisements if a.address.upper() == self.target_mac])
                if target_ads_count >= min_ads:
                    print(f"\n✅ 设备已唤醒！")
                    print(f"   收到 {target_ads_count} 次广播")
                    print(f"   开始2分钟广播计时（考虑±{self.test_config.get('sleep_tolerance', 5)}秒误差）...")
                    self.device_awake = True
                    self.awake_start_time = time.time()
                    return True
                
                # 显示等待进度
                progress = elapsed / wait_time * 100
                print(f"\r⏳ 等待唤醒... {progress:.1f}% | 已等: {elapsed:.0f}s | 剩余: {remaining:.0f}s", end="", flush=True)
                
                await asyncio.sleep(0.5)
            
            if not self.device_awake:
                print(f"\n\n❌ 在 {wait_time} 秒内未检测到设备唤醒")
                return False
            
            return True
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 等待被用户中断")
            return False
        except Exception as e:
            print(f"\n❌ 等待唤醒失败: {e}")
            return False
    
    async def monitor_broadcast_for_2_minutes(self) -> bool:
        """监控2分钟广播（考虑误差）"""
        if not self.device_awake or self.awake_start_time is None:
            print(f"❌ 设备未唤醒，无法监控")
            return False
        
        broadcast_duration = self.test_config.get('broadcast_duration', 120)
        tolerance = self.test_config.get('sleep_tolerance', 5)  # 误差容忍度
        
        # 计算考虑误差的监控时间范围
        min_broadcast_time = broadcast_duration - tolerance  # 最短广播时间
        max_broadcast_time = broadcast_duration + tolerance  # 最长广播时间
        
        print(f"\n" + "="*60)
        print("📡 开始2分钟广播监控（考虑误差）")
        print("="*60)
        print(f"   开始时间: {datetime.fromtimestamp(self.awake_start_time).strftime('%H:%M:%S')}")
        print(f"   期望广播时长: {broadcast_duration} 秒")
        print(f"   误差容忍度: ±{tolerance} 秒")
        print(f"   实际监控范围: {min_broadcast_time}-{max_broadcast_time} 秒")
        print(f"   预期结束时间范围:")
        print(f"     最早: {datetime.fromtimestamp(self.awake_start_time + min_broadcast_time).strftime('%H:%M:%S')}")
        print(f"     最晚: {datetime.fromtimestamp(self.awake_start_time + max_broadcast_time).strftime('%H:%M:%S')}")
        print("="*60)
        
        # 继续使用现有的扫描器
        if not self.is_scanning:
            print(f"❌ 扫描器未运行")
            return False
        
        try:
            print(f"\n📊 监控中（考虑±{tolerance}秒误差）...")
            
            # 监控到最大广播时间
            while time.time() < self.awake_start_time + max_broadcast_time:
                current_time = time.time()
                elapsed = current_time - self.awake_start_time
                
                if elapsed < min_broadcast_time:
                    # 在最小广播时间内
                    remaining = min_broadcast_time - elapsed
                    stage = "广播进行中"
                elif elapsed < max_broadcast_time:
                    # 在误差容忍范围内
                    remaining = max_broadcast_time - elapsed
                    stage = "误差容忍期"
                else:
                    # 已超过最大广播时间
                    break
                
                # 显示进度
                if elapsed < broadcast_duration:
                    progress = elapsed / broadcast_duration * 100
                else:
                    progress = 100
                
                print(f"\r📡 {stage}... {progress:.1f}% | 已过: {elapsed:.0f}s | 剩余: {remaining:.0f}s", end="", flush=True)
                
                await asyncio.sleep(1)
            
            print(f"\r广播监控完成，总时长: {time.time() - self.awake_start_time:.1f}s          ")
            return True
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 监控被用户中断")
            return False
        except Exception as e:
            print(f"\n❌ 监控失败: {e}")
            return False
    
    async def check_if_device_sleeping(self) -> bool:
        """检查设备是否进入休眠（考虑计时误差）"""
        search_time = self.test_config.get('search_after_broadcast', 10)
        tolerance = self.test_config.get('sleep_tolerance', 5)  # 误差容忍度
        
        print(f"\n" + "="*60)
        print("🔍 检查设备是否进入休眠（考虑误差）")
        print("="*60)
        print(f"   搜索时间: {search_time} 秒")
        print(f"   误差容忍度: ±{tolerance} 秒")
        print(f"   如果搜索不到设备，说明已进入休眠")
        print("="*60)
        
        # 停止之前的扫描
        await self.stop_scanning()
        
        # 重置广告记录，开始新的搜索
        self.advertisements.clear()
        self.device_last_seen.clear()
        
        try:
            self.scanner = BleakScanner(
                detection_callback=self.advertisement_handler
            )
            
            # 开始新的搜索
            await self.scanner.start()
            self.is_scanning = True
            
            print(f"\n🔍 开始搜索设备（考虑±{tolerance}秒误差）...")
            
            start_time = time.time()
            device_found_during_search = False
            last_detection_time = None
            
            while time.time() - start_time < search_time:
                elapsed = time.time() - start_time
                remaining = search_time - elapsed
                
                # 检查是否搜索到目标设备
                if self.target_mac in self.device_last_seen:
                    last_seen = self.device_last_seen[self.target_mac]
                    last_detection_time = last_seen
                    
                    # 计算从设备唤醒到现在的时间
                    if self.awake_start_time:
                        time_since_wakeup = last_seen - self.awake_start_time
                        
                        # 如果检测时间在误差范围内，可能是正常广播
                        if time_since_wakeup < self.test_config.get('broadcast_duration', 120) + tolerance:
                            print(f"\r📡 检测到广播（唤醒后{time_since_wakeup:.1f}s）", end="", flush=True)
                    
                    if not device_found_during_search:
                        device_found_during_search = True
                
                # 显示搜索进度
                progress = elapsed / search_time * 100
                if device_found_during_search:
                    if last_detection_time:
                        time_since_last_detection = time.time() - last_detection_time
                        print(f"\r🔍 搜索中... {progress:.1f}% | 发现设备（{time_since_last_detection:.0f}s前）", end="", flush=True)
                    else:
                        print(f"\r🔍 搜索中... {progress:.1f}% | 发现设备", end="", flush=True)
                else:
                    print(f"\r🔍 搜索中... {progress:.1f}% | 未发现设备", end="", flush=True)
                
                await asyncio.sleep(0.5)
            
            print(f"\r搜索完成，时长: {search_time} 秒          ")
            
            # 分析结果
            if device_found_during_search and last_detection_time:
                # 计算从唤醒到最后一次检测的时间
                time_since_wakeup = last_detection_time - self.awake_start_time
                expected_broadcast_time = self.test_config.get('broadcast_duration', 120)
                
                print(f"\n📊 分析结果:")
                print(f"   设备最后检测时间: 唤醒后 {time_since_wakeup:.1f} 秒")
                print(f"   期望广播时长: {expected_broadcast_time} 秒")
                print(f"   误差容忍度: ±{tolerance} 秒")
                
                # 判断是否在误差范围内
                if time_since_wakeup < expected_broadcast_time - tolerance:
                    print(f"   ⚠️  设备广播时间过短，可能有问题")
                    return False
                elif time_since_wakeup > expected_broadcast_time + tolerance:
                    print(f"   ⚠️  设备广播时间过长，可能未正确休眠")
                    return False
                else:
                    print(f"   ✅ 设备广播时间在误差范围内")
                    print(f"   ❌ 但仍在广播，可能未进入休眠")
                    return False
            else:
                print(f"\n✅ 未搜索到设备广播，设备已进入休眠")
                return True
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 搜索被用户中断")
            return False
        except Exception as e:
            print(f"\n❌ 搜索失败: {e}")
            return False
        finally:
            await self.stop_scanning()
    
    async def stop_scanning(self):
        """停止扫描"""
        if self.scanner and self.is_scanning:
            try:
                await self.scanner.stop()
                self.is_scanning = False
            except Exception as e:
                print(f"❌ 停止扫描失败: {e}")
    
    async def run_single_test(self) -> bool:
        """运行单次测试"""
        print(f"\n" + "="*60)
        print("🚀 开始休眠功能测试（考虑误差）")
        print("="*60)
        
        # 步骤1: 等待设备被摇晃唤醒
        print(f"\n1️⃣  等待设备唤醒")
        print(f"   ---------------")
        wakeup_success = await self.wait_for_device_wakeup()
        
        if not wakeup_success:
            print(f"❌ 测试失败: 设备未唤醒")
            return False
        
        # 步骤2: 监控2分钟广播（考虑误差）
        print(f"\n2️⃣  监控2分钟广播（考虑误差）")
        print(f"   ---------------")
        monitor_success = await self.monitor_broadcast_for_2_minutes()
        
        if not monitor_success:
            print(f"❌ 测试失败: 广播监控中断")
            return False
        
        # 步骤3: 检查设备是否进入休眠（考虑误差）
        print(f"\n3️⃣  检查设备是否休眠（考虑误差）")
        print(f"   ---------------")
        sleep_success = await self.check_if_device_sleeping()
        
        return sleep_success
    
    async def run_test(self) -> bool:
        """运行测试"""
        tolerance = self.test_config.get('sleep_tolerance', 5)
        
        print("="*60)
        print("心电衣休眠功能测试（考虑误差）")
        print("="*60)
        print("测试方法:")
        print("  1. 摇晃设备使其唤醒")
        print(f"  2. 程序检测到广播后，开始2分钟计时（±{tolerance}秒误差）")
        print(f"  3. 2分钟±{tolerance}秒后检查是否还能搜索到设备")
        print("  4. 搜不到 = 已休眠，搜得到 = 未休眠")
        print("="*60)
        
        print(f"\n📋 测试信息:")
        print(f"  目标设备: {self.target_mac}")
        print(f"  期望广播时长: {self.test_config.get('broadcast_duration', 120)} 秒")
        print(f"  误差容忍度: ±{tolerance} 秒")
        print(f"  搜索时长: {self.test_config.get('search_after_broadcast', 10)} 秒")
        print("="*60)
        
        print(f"\n⚠️  准备开始测试")
        print(f"   请确保设备在蓝牙范围内")
        print(f"   准备好后摇晃设备")
        
        input("\n按Enter键开始测试...")
        
        try:
            # 运行单次测试
            test_result = await self.run_single_test()
            
            # 显示测试结果
            self.display_test_result(test_result)
            
            return test_result
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 测试被用户中断")
            return False
        except Exception as e:
            print(f"\n❌ 测试过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def display_test_result(self, test_result: bool):
        """显示测试结果"""
        tolerance = self.test_config.get('sleep_tolerance', 5)
        
        print(f"\n" + "="*60)
        print("🎯 测试结果（考虑误差）")
        print("="*60)
        
        if test_result:
            print(f"\n✅ 测试通过！")
            print(f"   ✓ 设备被摇晃唤醒")
            print(f"   ✓ 进行了2分钟广播（考虑±{tolerance}秒误差）")
            print(f"   ✓ 2分钟后进入休眠（搜索不到设备）")
            print(f"\n🎉 心电衣休眠功能正常")
        else:
            print(f"\n❌ 测试失败")
            print(f"   ✗ 可能原因:")
            print(f"     • 设备未正确唤醒")
            print(f"     • 广播时长不符合2分钟±{tolerance}秒")
            print(f"     • 2分钟后设备仍在广播")
            print(f"\n⚠️  心电衣休眠功能可能有问题")
        
        print("="*60)

async def main():
    """主函数"""
    print("心电衣休眠功能测试（考虑误差）")
    print("版本: 2.1")
    print()
    
    print("使用方法:")
    print("  1. 运行程序，按Enter开始")
    print("  2. 摇晃设备使其唤醒")
    print("  3. 程序自动检测并开始2分钟计时（考虑误差）")
    print("  4. 2分钟后检查设备是否休眠")
    print("  5. 显示测试结果")
    print()
    
    # 创建测试器
    try:
        tester = SleepFunctionTesterSimple("config.yaml")
        
        # 运行测试
        success = await tester.run_test()
        
        print(f"\n" + "="*60)
        if success:
            print("✅ 休眠功能测试成功")
            print("   设备符合: 摇晃唤醒 → 2分钟广播 → 自动休眠")
        else:
            print("❌ 休眠功能测试失败")
            print("   请检查设备状态或重新测试")
        print("="*60)
        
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