"""
心率业务类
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
from core.api.dll_structs import PARAMS_MAP
from core.model.algorithm_result import AlgorithmResult


class HeartRateBusiness(Logger):
    """
    心率业务操作类
    1.算法计算逻辑运行中有四个主要的数据输入接口，
    分别为心率BCG数据注入接口、呼吸BCG数据注入接口、心率增益注入接口、呼吸增益注入接口，
    其中参与数值计算的是心率BCG数据以及呼吸BCG数据；心率增益与呼吸增益仅辅助判断某些状态的识别，如呼吸暂停或无人离位等，对实际的心率、呼吸计算值无影响；
    2.算法主线为心率计算，大量的算法内部系数或运行逻辑依赖心率算法，因此呼吸算法无法单独执行，需同步注入心率BCG数据与呼吸BCG数据才可计算呼吸值；
    3.算法运行参数配置方面：算法内部对全部的可配置参数均初始化了默认值，但是嵌入式端在调用算法时会重新修改参数，
    因此测试人员在测试算法效果前可以先沟通确定实际的参数配置值再对比准确度等指标，避免因参数值不同产生与实际情况不相同的结果；  
    """

    def __init__(self, alg):
        super().__init__(log_file="logs/heart_rate_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()
        
    def get_heart_rate(self, file_path, device_type):
        """
        获取心率（核心业务方法）
        
        流程说明：
        1. 读取输入数据文件（包含心率BCG数据和时间戳）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入数据并按64帧间隔获取心率计算结果
        6. 返回心率数据和时间戳
        
        Args:
            file_path: 输入数据文件路径（格式：时间戳,BCG数据）
            device_type: 设备类型标识
        
        Returns:
            tuple: (heart_rate_list, timestamp_list) - 心率列表和对应时间戳列表
        """
        self.log_info(f"开始获取心率，文件路径: {file_path}, 设备类型: {device_type}")
        
        heart_rate_data, timestamp_data = self.hr_rr_util.get_data_for_heart(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据")
        
        if not heart_rate_data:
            self.log_error("心率数据为空，无法计算")
            return [], []
            
        try:
            self.log_debug("初始化BCG算法库")
            self.alg.initBcgAlgAPI()
            
            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)  
            
            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")
                
            #  设置心率和呼吸增益
            self.alg.setHrAlgGainAPI(1)
            self.log_debug("设置心率增益为1")
            
            heart_rate_list = []    
            timestamp_list = []
                
            self.log_debug(f"开始处理数据，共 {len(heart_rate_data)} 帧")
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过
                
                if (i + 1) % (1 * 64) == 0:
                    heart_rate = self.alg.getHearRateAPI()
                    heart_rate_list.append(heart_rate)
                    timestamp_list.append(timestamp_data[i])
            
            self.log_info(f"心率计算完成，共生成 {len(heart_rate_list)} 个心率值")
            
        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise
            
        return AlgorithmResult(heart_rate_list, timestamp_list, data_type="heart_rate")
    
    
    
if __name__ == "__main__":
    from core.api import VSAlgorithmApi
    import matplotlib.pyplot as plt
    
    # file_path = r"E:\work\数据_测试集\BCG睡眠采集数据\解析数据\2026-10-16-2-zl-1-999-singlesensor_zengyi.txt"
    
    file_path = r"E:\work\数据_测试准备\BCG_ECG_14bit_64hz\0\BCG.txt"
    result = HeartRateBusiness(VSAlgorithmApi()).get_heart_rate(file_path, 1)
    ret_list = result.get_data()
    ret_timestamps = result.get_timestamps()
    
    print(f"算法输出心率数量: {len(ret_list)}")
    
    plt.figure(figsize=(24, 6))
    plt.plot(ret_timestamps, ret_list, linewidth=0.3, label="heart_rate")
    plt.xlabel("timestamp")
    plt.ylabel("heart_rate")
    plt.title("heart_rate data")
    plt.legend()
    plt.grid(True)
    plt.savefig("heart_rate_plot.png", dpi=150, bbox_inches="tight")
    print("图片已保存为 heart_rate_plot.png")
    

