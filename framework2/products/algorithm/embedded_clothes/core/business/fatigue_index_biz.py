import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger


class FatigueIndexBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/fatigue_index_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("FatigueIndexBusiness 初始化完成")

    def get_fatigue_index_list(self, sr, path, interval_seconds=30):
        """
        分段喂入加速度数据，按固定观测间隔采集疲劳指数序列

        param: sr 采样率  path 加速度数据文件路径  interval_seconds 每个观测段时长（秒）
        return: 各观测段疲劳指数列表
        """
        start_time = time.time()
        self.log_method_call("get_fatigue_index_list", sr=sr, path=path, interval_seconds=interval_seconds)

        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()

            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)

            # 读取数据文件
            self.log_debug(f"读取数据文件: {path}")
            data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(data)}")

            points_per_segment = int(interval_seconds * sr)
            num_segments = len(data) // points_per_segment
            fatigue_values = []

            self.log_debug(f"观测段数: {num_segments}, 每段点数: {points_per_segment}")
            for segment in range(num_segments):
                start_idx = segment * points_per_segment
                end_idx = start_idx + points_per_segment
                for i in range(start_idx, end_idx):
                    self.alg.send_data(data[i][0], data[i][1], data[i][2])
                fatigue = self.alg.extended.get_fatigue_index()
                fatigue_values.append(fatigue)
                self.log_debug(f"观测段 {segment + 1}/{num_segments}: 疲劳指数={fatigue}")

            self.log_debug(f"疲劳指数序列长度: {len(fatigue_values)}")
            self.log_execution_time("get_fatigue_index_list", start_time)
            self.log_method_return("get_fatigue_index_list", f"列表长度: {len(fatigue_values)}")

            return fatigue_values
        except Exception as e:
            self.log_error(f"get_fatigue_index_list 执行失败: {str(e)}")
            raise
