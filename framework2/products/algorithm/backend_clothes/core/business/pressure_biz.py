# -*- coding: utf-8 -*-
"""
压力业务类

实现每两个数据点获取一次压力指数，把数值存成列表，返回 FatiguePressureData 对象
"""
import os
import sys
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.utils.sleep_util import SleepUtil
from core.model.fatigue_pressure_info import FatiguePressureData


class PressureBusiness(Logger):
    """压力业务操作类"""

    def __init__(self, alg):
        super().__init__(log_file="logs/pressure_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.sleep_util = SleepUtil()

    def _read_data(self, file_path: str) -> list:
        """读取疲劳压力数据文件（与 awake_event 格式一致）"""
        return self.sleep_util.read_awake_event_data(file_path)

    def _get_pressure_list(self, username: str, data: list, use_history: bool = False) -> FatiguePressureData:
        """
        每两个数据点获取一次压力指数，存成列表，返回 FatiguePressureData 对象

        :param username: 用户名
        :param data: 数据列表
        :param use_history: 是否使用历史数据接口（AddHistoryData + GetHistoryPressureByTs）
        :return: FatiguePressureData 对象
        """
        if not data:
            return FatiguePressureData([], [], FatiguePressureData.INDEX_TYPE_PRESSURE, enable_plot=False)

        # 初始化算法
        self.log_info(f"初始化算法，用户: {username}")
        self.alg.vsCalorieInitAlgAPI(username)

        values = []
        timestamps = []

        try:
            # 每两个数据点添加并获取一次压力指数
            for i in range(0, len(data), 2):
                chunk = data[i:i + 2]

                # 添加当前数据点（每两个一组）
                for line in chunk:
                    if use_history:
                        self.alg.vsCalorieAddHistoryDataAPI(username, "1",
                                                            line['ts'], line['temp'], line['humi'],
                                                            line['status'], line['steps'],
                                                            line['intensity'], line['realtime_intensity'])
                    else:
                        self.alg.vsCalorieAddDataAPI(username, "1",
                                                     line['ts'], line['temp'], line['humi'],
                                                     line['status'], line['steps'],
                                                     line['intensity'], line['realtime_intensity'])

                # 以本组最后一个数据点的时间戳获取压力指数
                last_ts = chunk[-1]['ts']
                if use_history:
                    pressure = self.alg.vsCalorieGetHistoryPressureByTsAPI(username, last_ts)
                else:
                    pressure = self.alg.vsCalorieGetPressureByTsAPI(username, last_ts)

                values.append(pressure)
                timestamps.append(last_ts)
                self.log_info(f"第 {len(values)} 个数据点: ts={last_ts}, 压力指数={pressure}")
        finally:
            # 清除算法
            self.log_info("清除算法...")
            last_ts = data[-1]['ts'] if data else 0
            if use_history:
                self.alg.vsCalorieClearHistoryDataAPI(username, last_ts)
            else:
                self.alg.vsCalorieClearDataAPI(username, last_ts)

        return FatiguePressureData(values, timestamps, FatiguePressureData.INDEX_TYPE_PRESSURE)

    def get_pressure(self, username: str, file_path: str) -> FatiguePressureData:
        """
        获取压力指数（每两个数据点获取一次，存成列表）

        :param username: 用户名
        :param file_path: 数据文件路径
        :return: FatiguePressureData 对象（包含随时间变化的压力指数列表）
        """
        self.log_info(f"========== get_pressure 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}'")

        # 读取数据（必须在 DLL 操作前完成）
        self.log_info("开始读取数据...")
        data = self._read_data(file_path)
        self.log_info(f"数据读取完成，共 {len(data)} 条记录")

        return self._get_pressure_list(username, data, use_history=False)

    def get_pressure_by_ts(self, username: str, file_path: str, ts: int) -> FatiguePressureData:
        """
        获取指定时间压力指数（每两个数据点获取一次，存成列表）

        :param username: 用户名
        :param file_path: 数据文件路径
        :param ts: 查询时间戳（毫秒，保留参数兼容，实际按数据点时间戳逐组获取）
        :return: FatiguePressureData 对象
        """
        self.log_info(f"========== get_pressure_by_ts 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}', ts={ts}")

        # 读取数据（必须在 DLL 操作前完成）
        self.log_info("开始读取数据...")
        data = self._read_data(file_path)
        self.log_info(f"数据读取完成，共 {len(data)} 条记录")

        return self._get_pressure_list(username, data, use_history=False)

    def get_pressure_history(self, username: str, file_path: str, ts: int) -> FatiguePressureData:
        """
        获取历史压力指数（每两个数据点获取一次，存成列表）

        :param username: 用户名
        :param file_path: 数据文件路径
        :param ts: 查询时间戳（毫秒，保留参数兼容）
        :return: FatiguePressureData 对象
        """
        self.log_info(f"========== get_pressure_history 开始执行 ==========")
        self.log_info(f"参数: username='{username}', file_path='{file_path}', ts={ts}")

        # 读取数据（必须在 DLL 操作前完成）
        self.log_info("开始读取数据...")
        data = self._read_data(file_path)
        self.log_info(f"数据读取完成，共 {len(data)} 条记录")

        return self._get_pressure_list(username, data, use_history=True)


if __name__ == "__main__":
    from core.api import VSAlgorithmApi
    biz = PressureBusiness(VSAlgorithmApi())
    info = biz.get_pressure("test", "./datas/fatigue_pressure/vary_steps.txt")
    print(f"压力指数: {info}")

    info = biz.get_pressure_by_ts("test", "./datas/fatigue_pressure/vary_steps.txt", 1767197520000)
    print(f"指定时间压力指数: {info}")

    info = biz.get_pressure_history("test", "./datas/fatigue_pressure/vary_steps.txt", 1767197520000)
    print(f"历史压力指数: {info}")
