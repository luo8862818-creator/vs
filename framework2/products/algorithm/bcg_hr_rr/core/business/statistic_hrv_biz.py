"""
HRV统计业务
"""

import os
import sys
import ctypes

import numpy as np
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.heart_resp_util import HeartRespUtil
from core.api.dll_structs import PARAMS_MAP, HrvResultIndex
from core.model.algorithm_result import AlgorithmResult


class HRVBusiness(Logger):
    """
    HRV统计业务
    """

    def __init__(self, alg):
        super().__init__(log_file="logs/statistic_hrv_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()

    def get_hrv(self, file_path, device_type):
        """
        获取HRV（核心业务方法）
        
        流程说明：
        1. 读取输入数据文件（仅需心率BCG数据与时间戳，无需呼吸数据）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入心率BCG数据，每帧查询HRV计算结果（SDNN和数据质量）
        6. 过滤无效结果（SDNN<=0），返回有效SDNN数据和时间戳
        
        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG数据）
            device_type: 设备类型标识
        
        Returns:
            AlgorithmResult: 包含SDNN数据列表和时间戳列表的结果对象
        
        说明：
            HRV由心率算法主线推导，仅依赖心率BCG数据注入，不需要注入呼吸BCG数据；
            DLL内部按固定分析窗口输出HRV结果，因此结果数量远少于注入帧数。
        """
        self.log_info(f"开始获取HRV，文件路径: {file_path}, 设备类型: {device_type}")
        
        heart_rate_data, timestamp_data = self.hr_rr_util.get_data_for_heart(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据")
        
        if not heart_rate_data:
            self.log_error("数据为空，无法计算HRV")
            return AlgorithmResult([], [], data_type="hrv")
        
        try:
            self.log_debug("初始化BCG算法库")
            self.alg.initBcgAlgAPI()
            
            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)
            
            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")
            
            # 设置心率增益（HRV仅依赖心率主线，无需呼吸增益）
            self.alg.setHrAlgGainAPI(1)
            self.log_debug("设置心率增益为1")
            
            self.log_debug(f"开始处理数据，共 {len(heart_rate_data)} 帧")
            sdnn_list = []
            timestamp_list = []
            
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过
                
                sdnn, quality = self._get_hrv_result()
                if sdnn > 0:
                    sdnn_list.append(sdnn)
                    timestamp_list.append(timestamp_data[i])
                    self.log_debug(f"帧 {i}: SDNN={sdnn}, quality={quality}")
            
            self.log_info(f"HRV计算完成，共生成 {len(sdnn_list)} 个有效SDNN值")
            
        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise
        
        return AlgorithmResult(sdnn_list, timestamp_list, data_type="hrv")

    def _get_hrv_result(self):
        """
        内部方法：调用算法获取HRV结果
        
        通过调用getBcgHrvResultAPI获取8个HRV指标，提取SDNN和数据质量
        
        Returns:
            tuple: (sdnn, quality) - SDNN值和数据质量值，无有效结果时返回(-1, -1)
        """
        result = (ctypes.c_float * 8)()
        ret = self.alg.getBcgHrvResultAPI(result)
        if ret == 8:
            return result[HrvResultIndex.SDNN], result[HrvResultIndex.QUALITY]
        else:
            return -1, -1
