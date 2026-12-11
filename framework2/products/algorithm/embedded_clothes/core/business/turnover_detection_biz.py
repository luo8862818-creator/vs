import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger


class TurnoverDetectionBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/turnover_detection.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("TurnoverDetectionBusiness 初始化完成")

    def get_turnover_times(self, sr, path):
        """
        获取翻身次数：
        
        接口说明：嵌入式调用 get_lie_status 接口获取躺姿时，
        算法会统计是否有翻身，会累计，直到调用该接口后才会清零。
        
        param: sr 采样率 path 数据文件路径  
        return: 返回翻身次数
        """
        start_time = time.time()
        self.log_method_call("get_turnover_times_biz", sr=sr, path=path)
        
        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 获取数据并处理
            self.log_debug(f"读取数据文件: {path}")
            data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(data)}")
            
            sample_count = 0  # 累积样本计数器
            target_count = sr  # 目标采样点数（处理浮点采样率）

            # 传入数据并同时获取躺姿状态（这会触发翻身次数统计）
            self.log_debug("开始传入数据并检测躺姿...")
            for i in range(len(data)):
                self.alg.send_data(data[i][0], data[i][1], data[i][2])
                sample_count += 1
                # 当累积样本数达到目标时，获取躺姿状态（处理浮点采样率）
                if sample_count >= target_count:
                    sample_count -= target_count  # 保留余数，累积误差补偿
                    self.alg.get_lie_status()
            
            # 获取累计的翻身次数（调用后自动清零）
            turnover_times = self.alg.get_turnover_times()
            self.log_debug(f"获取到翻身次数: {turnover_times}")
            
            # 记录执行时间
            self.log_execution_time("get_turnover_times", start_time)
            self.log_method_return("get_turnover_times", turnover_times)
            
            # 返回结果
            return turnover_times
        except Exception as e:
            self.log_error(f"get_turnover_times 执行失败: {str(e)}")
            raise
