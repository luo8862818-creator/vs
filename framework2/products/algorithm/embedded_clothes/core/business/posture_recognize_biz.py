

import os
import sys

import time

from core.model import Status, LieStatus
from core.utils import DocOperator
from core.utils.logger import Logger


class PostureRecognizeBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/posture_recognize_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("PostureRecognizeBusiness 初始化完成")
        
    
    def get_status(self, sr,  path, level= 5, is_fall=False):
        """
        获取用户的运动状态：
        0,              // 安静
        1,              // 走路
        2,              // 跑步
        3,           	// 躺下
        4,          	// 跌倒
        5,             	// 未知状态
        6,   		// 疑似跌倒
        7,          	// 倒立
        
        param: sr 采样率  path 数据文件路径 level灵敏度等级
        return: 返回用户累计的运动状态
        """    
        start_time = time.time()
        self.log_method_call("get_status", sr=sr, path=path, level=level, is_fall=is_fall)
        
        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 设置设置跌倒灵敏度等级
            self.log_debug(f"设置跌倒灵敏度等级: {level}")
            self.alg.set_level(level)
            
            # 获取运动状态数据并处理※
            self.log_debug(f"读取数据文件: {path}")
            status_data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(status_data)}")
            
            status_list = []
            impact_list = []  # 每个采样点对应的跌倒冲击力
            sample_count = 0  # 累积样本计数器
            target_count = sr  # 目标采样点数（处理浮点采样率）

            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(status_data)):
                self.alg.send_data(status_data[i][0], status_data[i][1], status_data[i][2])
                sample_count += 1
                # 当累积样本数达到目标时，获取状态（处理浮点采样率）
                if sample_count >= target_count:
                    sample_count -= target_count  # 保留余数，累积误差补偿
                    # 获取用户运动状态码
                    status_code = self.alg.get_status()
                    status_list.append(status_code)
                    # 获取跌倒冲击力（每次状态采样后调用，记录该时刻的冲击力）
                    try:
                        impact = self.alg.get_fall_impact_force()
                    except Exception as ie:
                        impact = -1
                        self.log_debug(f"获取冲击力失败: {ie}")
                    impact_list.append(impact)
                    self.log_debug(f"采样点: status={status_code}, fall_impact={impact}")

            self.log_debug(f"状态列表长度: {len(status_list)}, 冲击力列表长度: {len(impact_list)}")

            # 获取运动状态信息
            status_message = Status(status_list, is_fall, fall_impact_list=impact_list)
            
            # 记录执行时间
            self.log_execution_time("get_status", start_time)
            self.log_method_return("get_status", str(status_message)[:100] + "..." if len(str(status_message)) > 100 else str(status_message))
            
            # 返回结果
            return status_message
        except Exception as e:
            self.log_error(f"get_status 执行失败: {str(e)}")
            raise

    def get_lie_status(self, sr, path, level=5):
        """
        获取躺姿状态：
        0,           // 不是躺下状态
        1,           // 平躺
        2,           // 趴着
        3,           // 左侧身
        4            // 右侧身
        
        param: sr 采样率  path 数据文件路径 level灵敏度等级
        return: 返回躺姿状态
        """
        start_time = time.time()
        self.log_method_call("get_lie_status", sr=sr, path=path, level=level)
        
        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 设置跌倒灵敏度等级
            self.log_debug(f"设置跌倒灵敏度等级: {level}")
            self.alg.set_level(level)
            
            # 获取运动状态数据并处理
            self.log_debug(f"读取数据文件: {path}")
            status_data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(status_data)}")
            
            lie_status_list = []
            sample_count = 0  # 累积样本计数器
            target_count = sr  # 目标采样点数（处理浮点采样率）

            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(status_data)):
                self.alg.send_data(status_data[i][0], status_data[i][1], status_data[i][2])
                sample_count += 1
                # 当累积样本数达到目标时，获取躺姿状态（处理浮点采样率）
                if sample_count >= target_count:
                    sample_count -= target_count  # 保留余数，累积误差补偿
                    # 获取躺姿状态码
                    lie_status_code = self.alg.get_lie_status()
                    lie_status_list.append(lie_status_code)
            
            self.log_debug(f"躺姿状态列表长度: {len(lie_status_list)}")
            
            # 获取躺姿状态信息
            lie_status_message = LieStatus(lie_status_list)
            
            # 记录执行时间
            self.log_execution_time("get_lie_status", start_time)
            self.log_method_return("get_lie_status", str(lie_status_message)[:100] + "..." if len(str(lie_status_message)) > 100 else str(lie_status_message))
            
            # 返回结果
            return lie_status_message
        except Exception as e:
            self.log_error(f"get_lie_status 执行失败: {str(e)}")
            raise
 