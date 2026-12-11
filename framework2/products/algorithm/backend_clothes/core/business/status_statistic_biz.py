# -*- coding: utf-8 -*-
"""
状态统计业务类
"""
import os
import sys


# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.sleep_util import SleepUtil
from core.model.status_statistic_data import StatusStatisticData
from core.utils.status_statistic_util import StatusStatisticUtil  # 预加载 matplotlib，避免 DLL 后导入崩溃

class StatusStatisticBusiness(Logger):
    """
    状态统计业务操作类
    """
    
    def __init__(self, alg):
        super().__init__(log_file="logs/status_statistic_biz.log", log_level="DEBUG", log_mode="verbose")
        self._auto_log_disabled = True
        self.alg = alg
        self.sleep_util = SleepUtil()

    def get_status_statistic(self, username: str, file_path: str):
        """
        获取状态统计信息

        :param username: 用户名
        :param file_path: 状态统计数据文件路径
        :return: StatusStatisticData 对象
        """
        self.log_info(f"========== get_status_statistic 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}'")

        # 读取数据
        self.log_info(f"开始读取数据...")
        data_info = self.sleep_util.read_tag_data_for_csv(file_path) if file_path.endswith(".csv") else self.sleep_util.read_tag_data(file_path)
        self.log_info(f"数据读取完成，共 {len(data_info['ts'])} 条记录")
     
        # 初始化统计算法
        self.log_info(f"开始初始化统计算法,用户名为{username}")
        init_ret = self.alg.vsCalorieInitStatusStatisticAlgAPI(username)
        self.log_info(f"初始化返回值: {init_ret}")
        
        # 添加数据
        self.log_info(f"开始添加数据...")
        add_count = 0
        for i in range(1, len(data_info['ts'])-1):
            start_ts = data_info['ts'][i]
            status = data_info['status'][i]
            temp = data_info['temp'][i]
            humi = data_info['humi'][i]
            stage = data_info['stage'][i]
            turn_over_num = data_info['turn_over_num'][i]
            steps = data_info['steps'][i] - data_info['steps'][i-1]
            if (steps < 0):
                steps = 0
            stop_ts = data_info['ts'][i+1]
            awake_num = data_info['awake_num'][i]
            body_move_num = data_info['body_move_num'][i]

            ret = self.alg.vsCalorieAddCacheDataForStatusStatisticAlgAPI(
                username, "1",
                start_ts*1000, stop_ts*1000,
                stage, turn_over_num, temp, steps, awake_num, body_move_num
            )
            if ret != 0:
                self.log_info(f"添加数据[{i}]返回非0值: {ret}")
            add_count += 1
        
        self.log_info(f"数据添加完成，共添加 {add_count} 条")
        
        self.log_info(f"开始获取状态统计信息...")
        info_list = self.alg.vsCalorieGetStatusInfoAPI(username)
        self.log_info(f"获取到 {len(info_list)} 段状态信息")
        
        # 转换为 StatusStatisticData 模型（立即拷贝 ctypes 内存，防止 DLL 操作后内存损坏）
        result = StatusStatisticData(info_list)
        self.log_info(result.show_status_info())
        
        # 清除统计算法（DLL 无返回值）
        self.alg.vsCalorieClearStatusStatisticAlgAPI(username)
        self.log_info("清除统计算法完成")
        
        return result
    


if __name__ == "__main__":
    file_path = "./datas/sleep/second_generation_label/nomal/zxy_20251211_4852001d0100_start_ts=1765473180-end_ts=1765497300.csv"
    
    from core.api import VSAlgorithmApi
    biz = StatusStatisticBusiness(VSAlgorithmApi())
    result = biz.get_status_statistic("test_user", file_path)
    
    print(f"\n=== 最终结果 ===")
    print(f"Result type: {type(result).__name__}")
    print(f"Segments: {len(result)}")
    print(f"Status: {result.status_text}")
    print(result.show_status_info())