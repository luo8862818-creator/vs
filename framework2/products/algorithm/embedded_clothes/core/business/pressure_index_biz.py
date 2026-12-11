import time

from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger
from core.utils.pressure_util import PressureIndexUtil


class PressureIndexBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/pressure_index_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("PressureIndexBusiness 初始化完成")

    def get_pressure_index_list(self, sr, path, category="temperature",
                                interval_seconds=5, fixed_acc=(0, 0, 0)):
        """
        按环境量序列分段喂入固定加速度，采集压力指数与环境偏离值序列

        param: sr 采样率  path 环境量数据文件路径  category temperature/humidity
               interval_seconds 每个观测段时长（秒）  fixed_acc 观测段内重复喂入的固定三轴
        return: dict，含 pressure/env/deviation 三个等长列表
        """
        start_time = time.time()
        self.log_method_call("get_pressure_index_list", sr=sr, path=path,
                             category=category, interval_seconds=interval_seconds)

        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()

            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)

            # 读取环境量序列
            self.log_debug(f"读取环境数据文件: {path}")
            env_data = DocOperator().parse_env_file(path, category)
            self.log_debug(f"环境数据点数: {len(env_data)}")

            if category == "humidity":
                comfort_low, comfort_high = PressureIndexUtil.COMFORT_HUMI_LOW, PressureIndexUtil.COMFORT_HUMI_HIGH
            else:
                comfort_low, comfort_high = PressureIndexUtil.COMFORT_TEMP_LOW, PressureIndexUtil.COMFORT_TEMP_HIGH

            points_per_segment = int(interval_seconds * sr)
            pressure_values = []
            env_values = []
            deviations = []

            for segment_idx, env_value in enumerate(env_data):
                # 传入环境量
                if category == "humidity":
                    self.alg.set_humi(int(env_value))
                else:
                    self.alg.set_temp(float(env_value))

                # 观测段内重复喂入固定加速度
                for _ in range(points_per_segment):
                    self.alg.send_data(fixed_acc[0], fixed_acc[1], fixed_acc[2])

                pressure = self.alg.extended.get_pressure_index()
                deviation = PressureIndexUtil.calculate_deviation(
                    env_value, comfort_low, comfort_high
                )
                pressure_values.append(pressure)
                env_values.append(env_value)
                deviations.append(deviation)
                self.log_debug(f"观测段 {segment_idx + 1}/{len(env_data)}: "
                               f"环境值={env_value}, 偏离={deviation:.2f}, 压力={pressure}")

            self.log_execution_time("get_pressure_index_list", start_time)
            self.log_method_return("get_pressure_index_list", f"列表长度: {len(pressure_values)}")

            return {
                "pressure": pressure_values,
                "env": env_values,
                "deviation": deviations,
            }
        except Exception as e:
            self.log_error(f"get_pressure_index_list 执行失败: {str(e)}")
            raise
