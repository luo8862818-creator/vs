
import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger


class SportIntensityBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/sport_intensity_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("SportIntensityBusiness 初始化完成")
        
    def get_intensity(self, sr, path):
        """
        获取用户的运动强度，
        会累计，直到调用该接口后才会清零
        
        param: sr 采样率 path 数据文件路径  
        return: 返回用户累计的运动强度
        """
        start_time = time.time()
        self.log_method_call("get_intensity", sr=sr, path=path)
        
        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 获取运动强度数据并处理※
            self.log_debug(f"读取数据文件: {path}")
            intensity_data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(intensity_data)}")
            
            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(intensity_data)):
                self.alg.send_data(intensity_data[i][0], intensity_data[i][1], intensity_data[i][2])
            
            # 获取用户累计运动强度
            intensity = self.alg.get_intensity()
            self.log_debug(f"获取到运动强度: {intensity}")
            
            # 记录执行时间
            self.log_execution_time("get_intensity", start_time)
            self.log_method_return("get_intensity", intensity)
            
            # 返回结果
            return intensity
        except Exception as e:
            self.log_error(f"get_intensity 执行失败: {str(e)}")
            raise     


    def get_realtime_intensity(self, sr, path):
        """
        获取实时运动强度，默认为最新历史10秒的平均值
        
        param: sr 采样率 path 数据文件路径  
        return: 返回实时运动强度列表，列表长度为数据点总数除以采样率（每秒一个值）
        """
        start_time = time.time()
        self.log_method_call("get_realtime_intensity", sr=sr, path=path)
        
        try:
            intensity_list = []
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 获取运动强度数据并处理※
            self.log_debug(f"读取数据文件: {path}")
            intensity_data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(intensity_data)}")
            
            sample_count = 0  # 累积样本计数器
            target_count = sr  # 目标采样点数（处理浮点采样率）

            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(intensity_data)):
                self.alg.send_data(intensity_data[i][0], intensity_data[i][1], intensity_data[i][2])
                sample_count += 1
                # 当累积样本数达到目标时，获取实时运动强度（处理浮点采样率）
                if sample_count >= target_count:
                    sample_count -= target_count  # 保留余数，累积误差补偿
                    intensity_list.append(self.alg.get_intensity())
            
            self.log_debug(f"实时运动强度列表长度: {len(intensity_list)}")
            
            # 记录执行时间
            self.log_execution_time("get_realtime_intensity", start_time)
            self.log_method_return("get_realtime_intensity", f"列表长度: {len(intensity_list)}")
            
            # 返回结果
            return intensity_list
        except Exception as e:
            self.log_error(f"get_realtime_intensity 执行失败: {str(e)}")
            raise  
    