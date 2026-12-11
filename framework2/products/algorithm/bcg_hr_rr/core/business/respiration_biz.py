"""
呼吸业务类
"""
import os
import sys

# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.heart_resp_util import HeartRespUtil
from core.api.dll_structs import PARAMS_MAP
from core.model.algorithm_result import AlgorithmResult


class RespirationBiz(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/respiration_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()
        
    def get_respiration(self, file_path, device_type):
        """
        获取呼吸率（核心业务方法，呼吸增益固定为1）

        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG数据,呼吸BCG数据）
            device_type: 设备类型标识

        Returns:
            AlgorithmResult: 呼吸率列表和对应时间戳列表，data_type="respiration"
        """
        return self._calc_respiration(file_path, device_type, resp_gain=1)

    def get_respiration_with_gain(self, file_path, device_type, resp_gain):
        """
        按指定呼吸增益获取呼吸率（呼吸暂停检测必须使用呼吸增益8）

        get_respiration 内部把呼吸增益固定为1，无法用于呼吸暂停场景，故单独提供本方法。

        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG数据,呼吸BCG数据）
            device_type: 设备类型标识
            resp_gain: 呼吸增益档位（合法范围1~8，呼吸暂停检测取默认档位8）

        Returns:
            AlgorithmResult: 呼吸率列表和对应时间戳列表，data_type="respiration"
        """
        return self._calc_respiration(file_path, device_type, resp_gain)

    def _calc_respiration(self, file_path, device_type, resp_gain):
        """
        获取呼吸率（核心业务方法）
        
        流程说明：
        1. 读取输入数据文件（包含心率BCG数据、呼吸BCG数据和时间戳）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入数据并按64帧间隔获取呼吸计算结果
        6. 返回呼吸数据和时间戳
        
        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG数据,呼吸BCG数据）
            device_type: 设备类型标识
        
        Returns:
            tuple: (resp_data, timestamp_list) - 呼吸率列表和对应时间戳列表
        """
        self.log_info(f"开始获取呼吸数据，文件路径: {file_path}, 设备类型: {device_type}, 呼吸增益: {resp_gain}")
        
        heart_rate_data, respiration_rate_data, timestamp_data = self.hr_rr_util.get_data_for_resp(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据，{len(respiration_rate_data)} 条呼吸数据")
        
        if not heart_rate_data:
            self.log_error("呼吸数据中包含心率数据、呼吸数据、时间戳数据为空，无法计算")
            return AlgorithmResult([], [], data_type="respiration")
        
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
            
            self.alg.setRespAlgGainAPI(resp_gain)
            self.log_debug(f"设置呼吸增益为{resp_gain}")    
            
            self.log_debug("开始逐帧注入数据并获取呼吸计算结果")
            resp_data = []
            timestamp_list = []
            for i in range(len(heart_rate_data)):
                
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过
                self.alg.setRespRateDataAPI(respiration_rate_data[i])      
                if i % 64 == 0:
                    resp_data.append(self.alg.getRespRateAPI())
                    timestamp_list.append(timestamp_data[i])
            self.log_info(f"呼吸计算完成，共生成 {len(resp_data)} 个呼吸值")
        
        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise    
                
        return AlgorithmResult(resp_data, timestamp_list, data_type="respiration")
    
if __name__ == "__main__":
    from core.api import VSAlgorithmApi
    import matplotlib.pyplot as plt
    
    file_path = r"E:\work\数据_测试集\BCG睡眠采集数据\解析数据\2026-10-16-2-zl-1-999-singlesensor_zengyi.txt"
    result = RespirationBiz(VSAlgorithmApi()).get_respiration(file_path, 1)
    ret_list = result.get_data()
    ret_timestamps = result.get_timestamps()
    
    print(f"算法输出呼吸数量: {len(ret_list)}")
    
    plt.figure(figsize=(24, 6))
    plt.plot(ret_timestamps, ret_list, linewidth=0.3, label="resp_rate")
    plt.xlabel("timestamp")
    plt.ylabel("respiration")
    plt.title("respiration data")
    plt.legend()
    plt.grid(True)
    plt.savefig("respiration_plot.png", dpi=150, bbox_inches="tight")
    print("图片已保存为 respiration_plot.png")
      