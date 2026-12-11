import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger


class CalorieBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/calorie_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("CalorieBusiness 初始化完成")

    def get_calorie(self, sr, path):
        """
        喂入加速度数据，获取累计卡路里消耗

        param: sr 采样率  path 加速度数据文件路径
        return: 卡路里消耗值
        """
        start_time = time.time()
        self.log_method_call("get_calorie", sr=sr, path=path)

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

            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(data)):
                self.alg.send_data(data[i][0], data[i][1], data[i][2])

            calorie = self.alg.extended.get_calorie()
            self.log_debug(f"获取到卡路里: {calorie}")

            self.log_execution_time("get_calorie", start_time)
            self.log_method_return("get_calorie", calorie)

            return calorie
        except Exception as e:
            self.log_error(f"get_calorie 执行失败: {str(e)}")
            raise
