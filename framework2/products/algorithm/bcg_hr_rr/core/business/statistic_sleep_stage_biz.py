"""
睡眠阶段统计业务
"""

import os
import sys

import numpy as np
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.heart_resp_util import HeartRespUtil
from core.api.dll_structs import PARAMS_MAP, SleepStage
from core.model.algorithm_result import AlgorithmResult


class SleepStageBusiness(Logger):
    """
    睡眠阶段统计业务
    """

    def __init__(self, alg):
        super().__init__(log_file="logs/statistic_sleep_stage_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()

    def get_sleep_stage(self, file_path, device_type):
        """
        获取睡眠阶段（核心业务方法）
        
        流程说明：
        1. 读取输入数据文件（包含心率BCG数据、呼吸BCG数据和时间戳）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入心率与呼吸BCG数据，并按128帧间隔获取睡眠分期结果
        6. 返回睡眠阶段数据和时间戳
        
        睡眠阶段值定义：
            1 - 清醒 (SleepStage.WAKE_STAGE)
            2 - 快速眼动REM (SleepStage.REM_STAGE)
            3 - 浅睡 (SleepStage.LIGHT_STAGE)
            4 - 深睡 (SleepStage.DEEP_STAGE)
        
        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG数据,呼吸BCG数据）
            device_type: 设备类型标识
        
        Returns:
            AlgorithmResult: 包含睡眠阶段数据列表和时间戳列表的结果对象
        """
        self.log_info(f"开始获取睡眠阶段，文件路径: {file_path}, 设备类型: {device_type}")
        
        heart_rate_data, respiration_rate_data, timestamp_data = self.hr_rr_util.get_data_for_resp(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据，{len(respiration_rate_data)} 条呼吸数据")
        
        if not heart_rate_data:
            self.log_error("数据为空，无法计算睡眠阶段")
            return AlgorithmResult([], [], data_type="sleep_stage")
        
        try:
            self.log_debug("初始化BCG算法库")
            self.alg.initBcgAlgAPI()
            
            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)
            
            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")
            
            # 设置心率和呼吸增益
            self.alg.setHrAlgGainAPI(1)
            self.log_debug("设置心率增益为1")
            
            self.alg.setRespAlgGainAPI(1)
            self.log_debug("设置呼吸增益为1")
            
            self.log_debug(f"开始处理数据，共 {len(heart_rate_data)} 帧")
            sleep_stage_list = []
            timestamp_list = []
            
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过
                self.alg.setRespRateDataAPI(respiration_rate_data[i])
                
                if i % 128 == 0:
                    stage = self.alg.getSleepStageAPI()
                    sleep_stage_list.append(stage)
                    timestamp_list.append(timestamp_data[i])
                    self.log_debug(f"帧 {i}: 睡眠阶段={stage}")
            
            self.log_info(f"睡眠阶段计算完成，共生成 {len(sleep_stage_list)} 个睡眠阶段值")
            
        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise
        
        return AlgorithmResult(sleep_stage_list, timestamp_list, data_type="sleep_stage")
