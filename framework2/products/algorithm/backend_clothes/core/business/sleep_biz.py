# -*- coding: utf-8 -*-
"""
睡眠业务类
"""
import os
import sys
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.sleep_util import SleepUtil
from core.model import SleepData


class SleepBusiness(Logger):
    """睡眠业务操作类"""
    
    def __init__(self, alg):
        super().__init__(log_file="logs/sleep_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.sleep_util = SleepUtil()
    
    def get_sleep_for_clothes(self, username: str, file_path: str) -> str:
        """
        获取睡眠信息(二代标签)
        
        :param username: 用户名
        :param file_path: 睡眠数据文件路径
        :return: 格式化的睡眠信息字符串
        """
        self.log_info(f"========== get_sleep_for_clothes 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}'")
        
        # 读取睡眠数据
        self.log_info("开始读取睡眠数据...")
        data_info = self.sleep_util.read_tag_data_for_csv(file_path) if file_path.endswith(".csv") else self.sleep_util.read_tag_data(file_path)
        
        # 初始化睡眠算法
        self.log_info(f"初始化睡眠算法，用户: {username}")
        self.alg.vsCalorieInitSleepAlgAPI(username)
        
        # 添加睡眠数据
        self.log_info(f"开始添加睡眠阶段数据...")        
        for i in range(1, len(data_info['ts'])-1):
            ts = data_info['ts'][i]
            date = data_info['date'][i]
            status = data_info['status'][i]
            temp = data_info['temp'][i]
            humi = data_info['humi'][i]
            stage = data_info['stage'][i]
            turn_over_num = data_info['turn_over_num'][i]
            steps = data_info['steps'][i] - data_info['steps'][i-1]
            if (steps < 0):
                steps = 0
            duration = (data_info['ts'][i+1] - data_info['ts'][i])
            awake_num = data_info['awake_num'][i]
            body_move_num = data_info['body_move_num'][i]
            self.alg.vsCalorieAddSleepStageAPI(username, "1", ts*1000, duration*1000, stage, turn_over_num, temp, steps, awake_num, body_move_num)
        
        # 获取睡眠信息
        self.log_info("获取睡眠信息...")    
        info = self.alg.vsCalorieGetSleepInfoAPI(username)
                 
        # 清除睡眠算法
        self.log_info("清除睡眠算法...")
        self.alg.vsCalorieClearSleepAlgAPI(username)
        
        # 显示睡眠数据
        self.log_info("显示睡眠信息...")
        info = SleepData(info)
        
        return info            
    
    def get_sleep_for_sc01(self, username: str, file_path: str):
        """获取睡眠信息(SC01)"""   
        return self.alg.vsCalorieGetSleepInfoForSC01API(username)
    
    
    def get_sleep_for_mattress(self, username: str, file_path: str):
        """
        获取睡眠信息(床垫)
        
        :param username: 用户名 file_path: 睡眠数据文件路径
        :return: 格式化的睡眠信息字符串
        """
        self.log_info(f"========== get_sleep_for_mattress 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}'")
        
        # 读取睡眠数据
        self.log_info("开始读取睡眠数据...")
        mattress_info = self.sleep_util.read_mattress_data(file_path)
        
        # 初始化睡眠算法
        self.log_info(f"初始化睡眠算法，用户: {username}")
        self.alg.vsCalorieInitSleepAlgForMattressAPI(username)
        
        # 添加睡眠数据
        self.log_info(f"开始添加睡眠数据...")
        for line in mattress_info:
            self.alg.vsCalorieAddSleepDataForMattressAPI(username,
                                                        "1", 
                                                        line['ts'], 
                                                        2*60*1000, 
                                                        line['hr'], 
                                                        line['resp'], 
                                                        0, 
                                                        line['quality'], 
                                                        line['quiet_percent'], 
                                                        line['body_move_percent'], 
                                                        line['hr_std'], 
                                                        line['resp_std'])
        
        # 获取睡眠信息
        self.log_info("获取睡眠信息...")    
        info = self.alg.vsCalorieGetSleepInfoForMattressAPI(username)
        
        # 清除睡眠算法
        self.log_info("清除睡眠算法...")
        self.alg.vsCalorieClearSleepAlgForMattressAPI(username)
        
        # 显示睡眠数据
        self.log_info("显示睡眠信息...")
        sleep_info = SleepData(info)
        return sleep_info
    
    
    def get_awake_event(self, username: str, file_path: str):
        """
        获取唤醒事件
        
        :param username: 用户名 file_path: 唤醒事件数据文件路径
        :return: 格式化的唤醒事件字符串
        """
        self.log_info(f"========== get_awake_event 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}'")
        
        # 初始化唤醒事件标签
        alg_label = 0
        
        # 读取唤醒事件数据
        self.log_info("开始读取唤醒事件数据...")
        if file_path.endswith(".txt"):
            data = self.sleep_util.read_awake_event_data(file_path)
            
        # 初始化唤醒事件算法
        self.log_info(f"初始化唤醒事件算法，用户: {username}")
        self.alg.vsCalorieInitAlgAPI(username)
        
        # 添加唤醒事件数据
        self.log_info(f"开始添加唤醒事件数据...")
        for line in data:
            self.alg.vsCalorieAddDataAPI(username, 
                                               "1", 
                                               line['ts'], 
                                               line['temp'], 
                                               line['humi'], 
                                               line['status'], 
                                               line['steps'], 
                                               line['intensity'], 
                                               line['realtime_intensity'])
        
        # 获取唤醒事件信息
        self.log_info("获取唤醒事件信息...")    
        is_wake_up = self.alg.vsGetWakeUpEventAPI(username)
        
        if is_wake_up:
            alg_label = 1
        
        return alg_label
                
                
                
if __name__ == "__main__":
    from core.api import VSAlgorithmApi
    info = SleepBusiness(VSAlgorithmApi()).get_sleep_for_clothes("test", "./datas/sleep/zxy_20251211_4852001d0100_start_ts=1765473180-end_ts=1765497300.csv")
    print(info) 
    
    info = SleepBusiness(VSAlgorithmApi()).get_sleep_for_mattress("test", r"E:\work\V1.2.29\V1.2.29\床垫睡眠数据\2026-02-14-2-nqc-1-999-singlesensor-processed.txt")
    print(info)
    
    awake = SleepBusiness(VSAlgorithmApi()).get_awake_event("test", r"E:\work\V1.2.29\V1.2.29\datasets\睡眠\测试唤醒\awake_event_lie_duration_1800000_walk_duration_60000_step_max_num_None_0.txt")
    print(awake)
    
    
    