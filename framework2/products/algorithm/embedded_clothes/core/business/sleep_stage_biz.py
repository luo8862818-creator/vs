import time

from core.model import SleepStageReport
from core.utils.doc_operator import DocOperator
from core.utils.logger import Logger
from core.utils.timestamp_util import TimestampUtil


class SleepStageBusiness(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/sleep_stage_biz.log", log_level="DEBUG")
        self.alg = alg
        self.log_info("SleepStageBusiness 初始化完成")

    def get_sleep_stages(self, sr, acc_path, ts_path=None, sleep_params=None):
        """
        喂入加速度（可选对齐时间戳），采集并合并睡眠阶段序列

        param: sr 采样率  acc_path 加速度文件路径  ts_path 毫秒时间戳文件路径（可选）
               sleep_params 可选的睡眠参数列表，格式 [[code, value], ...]
        return: SleepStageReport 睡眠阶段报告模型
        """
        start_time = time.time()
        self.log_method_call("get_sleep_stages", sr=sr, acc_path=acc_path,
                             ts_path=ts_path, sleep_params=sleep_params)

        try:
            # 初始化算法
            self.log_debug("初始化算法")
            self.alg.init_alg()

            # 设置采样率
            self.log_debug(f"设置采样率: {sr}")
            self.alg.set_sample_rate(sr)

            # 可选：下发睡眠调参（code 101~105）
            if sleep_params:
                for code, value in sleep_params:
                    self.log_debug(f"设置睡眠参数: code={code}, value={value}")
                    self.alg.extended.set_sleep_params(code, value)

            # 标记入睡起始时间
            if ts_path:
                self.log_debug(f"读取时间戳文件: {ts_path}")
                ts_list = DocOperator().parse_ts_file(ts_path)
                start_ts = ts_list[0] // 1000
                packed = TimestampUtil.to_packed_timestamp(start_ts)
                self.log_debug(f"入睡起始 Unix 时间戳: {start_ts}, 打包值: {packed}")
                self.alg.extended.set_data_by_light_sleep(packed, 0)

            # 读取加速度数据
            self.log_debug(f"读取加速度文件: {acc_path}")
            data = DocOperator().parse_file_content(acc_path)
            self.log_debug(f"数据点数: {len(data)}")

            stage_list = []
            sample_count = 0
            target_count = sr

            self.log_debug("开始传入数据并采集睡眠阶段...")
            for i in range(len(data)):
                self.alg.send_data(data[i][0], data[i][1], data[i][2])
                sample_count += 1
                if sample_count >= target_count:
                    sample_count -= target_count
                    stage = self.alg.extended.get_sleep_stage()
                    if stage.start_ts == 0 or stage.stop_ts == 0:
                        continue
                    if not stage_list or stage.stage != stage_list[-1].stage:
                        stage_list.append(stage)
                    else:
                        # 相同阶段，更新结束时间
                        stage_list[-1].stop_ts = stage.stop_ts

            self.log_debug(f"睡眠阶段段数: {len(stage_list)}")
            report = SleepStageReport(stage_list)

            self.log_execution_time("get_sleep_stages", start_time)
            self.log_method_return("get_sleep_stages", str(report)[:100])

            return report
        except Exception as e:
            self.log_error(f"get_sleep_stages 执行失败: {str(e)}")
            raise
