# -*- coding: utf-8 -*-
"""
睡眠综合信息数据类
"""
import os

from core.utils.logger import Logger
from core.utils.sleep_util import SleepUtil
from core.api.dll_structs import SleepInfo

SleepStage = ['清醒', '快速眼动', '浅睡', '深睡'] 

class SleepData(Logger):
    """睡眠综合信息数据类"""  
    
    def __init__(self, sleep_info: SleepInfo):
        """
        初始化睡眠数据

        :param sleep_info: SleepInfo 结构体对象，包含睡眠数据
        """
        super().__init__(log_file="logs/sleep_data.log", log_level="DEBUG")
        self.sleep_info = sleep_info
        self.sleep_util = SleepUtil()
        self.show_sleep_info()
        # 自动生成睡眠阶段图并附加到 Allure 报告
        self._plot_and_attach()

    def _plot_and_attach(self):
        """生成睡眠阶段图并附加到 Allure 报告"""
        try:
            plot_path = self.sleep_util.plot_sleep_info(self)
            if plot_path and os.path.exists(plot_path):
                if self._allure:
                    try:
                        self._allure.attach.file(
                            plot_path,
                            name="睡眠阶段图",
                            attachment_type=self._allure.attachment_type.PNG
                        )
                    except Exception:
                        pass
        except Exception as e:
            self.log_error(f"生成睡眠阶段图失败: {e}")
        
    def show_sleep_info(self):
        """
        显示睡眠信息
        """
        try:
            info = ""
            info += f"入睡时间：{self.sleep_util.ts_to_datetime(self.sleep_info.sleep_ts)}\n"
            info += f"清醒时间：{self.sleep_util.ts_to_datetime(self.sleep_info.awake_ts)}\n"
            info += f"睡眠时长：{self.sleep_info.sleep_duration/1000/60:.1f} 分钟\n"
            info += f"睡眠得分：{self.sleep_info.score} 分\n"
            info += f"深睡时长：{self.sleep_info.deep_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.deep_percent*100:.1f}%\n"
            info += f"浅睡时长：{self.sleep_info.light_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.light_percent*100:.1f}%\n"
            info += f"快速眼动时长：{self.sleep_info.rem_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.rem_percent*100:.1f}%\n"
            info += f"清醒次数：{self.sleep_info.awake_count} 次，清醒时长：{self.sleep_info.awake_duration/1000/60:.1f} 分钟\n"
            info += f"翻身次数：{self.sleep_info.turn_over_num} 次\n"
            info += f"体动次数：{self.sleep_info.body_movement_num} 次\n"
            info += f"详细睡眠分期如下：\n"
            for i in range(self.sleep_info.sleep_stage_num):
                info += f"\t{SleepStage[self.sleep_info.sleep_stage_list[i].stage]}: {self.sleep_util.ts_to_datetime(self.sleep_info.sleep_stage_list[i].start_ts)} ~ {self.sleep_util.ts_to_datetime(self.sleep_info.sleep_stage_list[i].stop_ts)}\n"
        except Exception as e:
            info += f"错误信息：{e}\n"
        return info
    
    def __repr__(self):
        """返回睡眠信息的字典格式表示"""
        try:
            return str({
                "入睡时间": self.sleep_util.ts_to_datetime(self.sleep_info.sleep_ts),
                "清醒时间": self.sleep_util.ts_to_datetime(self.sleep_info.awake_ts),
                "睡眠时长": f"{self.sleep_info.sleep_duration/1000/60:.1f} 分钟",
                "睡眠得分": f"{self.sleep_info.score} 分",
                "深睡时长": f"{self.sleep_info.deep_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.deep_percent*100:.1f}%",
                "浅睡时长": f"{self.sleep_info.light_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.light_percent*100:.1f}%",
                "快速眼动时长": f"{self.sleep_info.rem_duration/1000/60:.1f} 分钟，占比：{self.sleep_info.rem_percent*100:.1f}%",
                "清醒次数": f"{self.sleep_info.awake_count} 次，清醒时长：{self.sleep_info.awake_duration/1000/60:.1f} 分钟",
                "翻身次数": f"{self.sleep_info.turn_over_num} 次",
                "体动次数": f"{self.sleep_info.body_movement_num} 次"
            })
        except Exception as e:
            return f"{{'错误信息': '{e}'}}"
