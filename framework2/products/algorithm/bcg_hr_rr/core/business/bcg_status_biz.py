"""
BCG状态查询业务类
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



class BcgStatusBiz(Logger):
    """
    BCG状态查询业务类
    """
    def __init__(self, alg):
        super().__init__(log_file="logs/bcg_status_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()

    def get_bcg_hr_status(self, file_path, device_type):
        """
        获取心率BCG活动状态（核心业务方法）

        流程说明：
        1. 读取输入数据文件（包含心率BCG数据和时间戳）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入数据并按64帧间隔获取BCG状态结果
        6. 返回状态结果对象

        Args:
            file_path: 输入数据文件路径（格式：时间戳,BCG数据）
            device_type: 设备类型标识

        Returns:
            AlgorithmResult: data_list为状态值列表（0-未知,1-无人,2-安静,3-体动,4-使用中未知），
                             timestamp_list为对应时间戳列表，data_type="bcg_hr_status"
        """
        self.log_info(f"开始获取心率BCG状态，文件路径: {file_path}, 设备类型: {device_type}")

        heart_rate_data, timestamp_data = self.hr_rr_util.get_data_for_heart(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据")

        if not heart_rate_data:
            self.log_error("心率数据为空，无法计算")
            return AlgorithmResult([], [], data_type="bcg_hr_status")

        try:
            self.log_debug("初始化BCG算法库")
            self.alg.initBcgAlgAPI()

            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)

            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")

            ts = []
            bcg_hr_status = []

            self.log_debug(f"开始处理数据，共 {len(heart_rate_data)} 帧")
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过

                if (i + 1) % (1 * 64) == 0:
                    bcg_hr_status.append(self.alg.getBcgStatusAPI())
                    ts.append(timestamp_data[i])

            self.log_info(f"BCG心率状态查询完成，共获取 {len(bcg_hr_status)} 个状态")
        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise

        return AlgorithmResult(bcg_hr_status, ts, data_type="bcg_hr_status")

    def get_bcg_resp_status(self, file_path, device_type):
        """
        获取呼吸BCG活动状态（核心业务方法）

        流程说明：
        1. 读取输入数据文件（包含呼吸BCG数据和时间戳）
        2. 初始化算法库
        3. 设置设备类型参数
        4. 设置算法参数
        5. 逐帧注入数据并按64帧间隔获取呼吸状态结果
        6. 返回状态结果对象

        Args:
            file_path: 输入数据文件路径（格式：时间戳,心率BCG,呼吸BCG）
            device_type: 设备类型标识

        Returns:
            AlgorithmResult: data_list为状态值列表（0-未知,1-呼吸,2-呼吸暂停），
                             timestamp_list为对应时间戳列表，data_type="bcg_resp_status"
        """
        self.log_info(f"开始获取呼吸BCG状态，文件路径: {file_path}, 设备类型: {device_type}")

        resp_data, heart_rate_data, timestamp_data = self.hr_rr_util.get_data_for_resp(file_path)
        self.log_info(f"读取到 {len(resp_data)} 条呼吸数据")

        if not resp_data:
            self.log_error("呼吸数据为空，无法计算")
            return AlgorithmResult([], [], data_type="bcg_resp_status")

        try:
            self.log_debug("初始化BCG算法库")
            self.alg.initBcgAlgAPI()

            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)

            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")

            # 增益从数据文件倒数第二列(心率增益)和最后一列(呼吸增益)读取；-1表示未指定、用默认档位4
            file_hr_gain, file_resp_gain = self.hr_rr_util.get_gains(file_path)
            hr_gain = file_hr_gain if file_hr_gain != -1 else 4
            resp_gain = file_resp_gain if file_resp_gain != -1 else 4
            self.log_debug(f"设置心率增益={hr_gain}，呼吸增益={resp_gain}（文件值: hr={file_hr_gain}, resp={file_resp_gain}）")
            self.alg.setHrAlgGainAPI(hr_gain)
            self.alg.setRespAlgGainAPI(resp_gain)

            ts = []
            bcg_resp_status = []

            self.log_debug(f"开始处理数据，共 {len(heart_rate_data)} 帧")
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过                              
                self.alg.setRespRateDataAPI(resp_data[i])
                if (i + 1) % (1 * 64) == 0:
                    bcg_resp_status.append(self.alg.getRespStatusAPI())
                    ts.append(timestamp_data[i])

            self.log_info(f"BCG呼吸状态查询完成，共获取 {len(bcg_resp_status)} 个状态")

        except OSError as e:
            self.log_error(f"算法调用异常: {e}")
            raise

        return AlgorithmResult(bcg_resp_status, ts, data_type="bcg_resp_status")


if __name__ == "__main__":
    import matplotlib.pyplot as plt
    from core.api import VSAlgorithmApi
    biz = BcgStatusBiz(VSAlgorithmApi())
    ret = biz.get_bcg_hr_status(r"E:\work\bcg_hr_rr\datas\BCG_ECG_14bit_64hz\2026-10-20-2-zl-1-999-singlesensor_zengyi.txt", 1)
    hr_status, hr_ts = ret.get_data(), ret.get_timestamps()

    plt.figure(figsize=(24, 4))
    plt.plot(hr_ts, hr_status, linewidth=0.8, marker="o", markersize=3, label="hr_status")
    plt.xlabel("timestamp")
    plt.ylabel("hr_status")
    plt.title("BCG Heart-Rate Status")
    plt.legend()
    plt.grid(True)
    plt.savefig("bcg_hr_status_plot.png", dpi=150, bbox_inches="tight")
    print("图片已保存为 bcg_hr_status_plot.png")
