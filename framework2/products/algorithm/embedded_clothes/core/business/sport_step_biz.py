

import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger


class SportStepBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/sport_step_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("SportStepBusiness 初始化完成")

    def get_steps(self, sr, path):
        """
        获取用户的活动量：
        会累计，直到调用该接口后才会清零
        
        param: sr 采样率 path 数据文件路径  
        return: 返回用户累计的运动量
        """
        start_time = time.time()
        self.log_method_call("get_steps", sr=sr, path=path)
        
        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()
            
            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)
            
            # 获取运动强度数据并处理※
            self.log_debug(f"读取数据文件: {path}")
            step_data = DocOperator().parse_file_content(path)
            self.log_debug(f"数据点数: {len(step_data)}")
            
            # 传入数据
            self.log_debug("开始传入数据...")
            for i in range(len(step_data)):
                self.alg.send_data(step_data[i][0], step_data[i][1], step_data[i][2])
            
            # 获取用户累计运动量
            steps = self.alg.get_steps()
            self.log_debug(f"获取到步数: {steps}")
            
            # 记录执行时间
            self.log_execution_time("get_steps", start_time)
            self.log_method_return("get_steps", steps)
            
            # 返回结果
            return steps
        except Exception as e:
            self.log_error(f"get_steps 执行失败: {str(e)}")
            raise     
