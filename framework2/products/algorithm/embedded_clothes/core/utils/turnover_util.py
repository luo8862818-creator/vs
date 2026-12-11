from .logger import Logger

class TurnoverUtil(Logger):
    def __init__(self):
        super().__init__(log_file="logs/turnover_util.log", log_level="DEBUG")
        self.log_info("TurnoverUtil 初始化完成")
        
    def assert_turnover_zero(self, actual_turnover_times: int , alg_turnover_times: int):
        """
        断言实际翻转次数与算法翻转次数是否一致
        
        param: actual_turnover_times 实际翻转次数  alg_turnover_times 算法翻转次数
        """
        if actual_turnover_times == alg_turnover_times:
            self.log_debug(f"断言实际翻转次数与算法翻转次数一致: {actual_turnover_times}")
            return True
        else:
            self.log_error(f"断言实际翻转次数与算法翻转次数不一致: { actual_turnover_times != alg_turnover_times}")
            return False
    
