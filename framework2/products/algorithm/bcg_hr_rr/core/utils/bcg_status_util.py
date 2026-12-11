"""
BCG状态数据处理工具模块
提供BCG心率/呼吸状态结果绘图和断言等工具函数和工具类

主要功能：
1. 图表绘制：绘制BCG状态阶梯图（含分段底色）
2. 结果断言：断言BCG状态结果(数量>0且值在有效枚举范围内)
"""
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from datetime import datetime

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

from core.utils.logger import Logger


class BcgStatusUtil(Logger):
    """
    BCG状态数据处理工具类（带自动日志）

    继承自 Logger，自动记录所有方法调用和返回值
    提供BCG状态结果的绘图功能，以及结果有效性断言

    心率BCG状态枚举(BodyState)：
        0 - 未知（数据不足）
        1 - 无人
        2 - 安静
        3 - 体动
        4 - 使用中未知

    呼吸BCG状态枚举(RespState)：
        0 - 未知
        1 - 呼吸
        2 - 呼吸暂停
    """

    # 心率BCG状态配色映射
    HR_STATUS_COLOR_MAP = {
        0: "#d5d8dc",  # 未知（数据不足）- 灰色
        1: "#f5b7b1",  # 无人 - 浅红
        2: "#82e0aa",  # 安静 - 浅绿
        3: "#f8c471",  # 体动 - 橙色
        4: "#aeb6bf",  # 使用中未知 - 深灰
    }

    # 心率BCG状态文字映射
    HR_STATUS_LABEL_MAP = {
        0: "未知(数据不足)",
        1: "无人",
        2: "安静",
        3: "体动",
        4: "使用中未知",
    }

    # 呼吸BCG状态配色映射
    RESP_STATUS_COLOR_MAP = {
        0: "#d5d8dc",  # 未知 - 灰色
        1: "#85c1e9",  # 呼吸 - 蓝色
        2: "#f5b7b1",  # 呼吸暂停 - 浅红
    }

    # 呼吸BCG状态文字映射
    RESP_STATUS_LABEL_MAP = {
        0: "未知",
        1: "呼吸",
        2: "呼吸暂停",
    }

    def __init__(self, log_file: str = "logs/bcg_status_util.log", log_level: str = "INFO", log_mode: str = "simple"):
        """
        初始化工具类

        Args:
            log_file: 日志文件路径
            log_level: 日志级别
            log_mode: 日志模式
        """
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode)

    def _get_status_maps(self, status_type):
        """根据状态类型返回对应的配色和标签映射"""
        if status_type == "resp":
            return dict(self.RESP_STATUS_COLOR_MAP), dict(self.RESP_STATUS_LABEL_MAP)
        return dict(self.HR_STATUS_COLOR_MAP), dict(self.HR_STATUS_LABEL_MAP)

    def plot_bcg_status(self, status_list, timestamp_list, save_path=None, status_type="hr", title=None):
        """
        绘制BCG状态阶梯图（精准反映实际状态变化，不对数据做平滑）

        Args:
            status_list: 状态值列表
            timestamp_list: 对应的时间戳列表
            save_path: 图片保存路径，None表示不保存
            status_type: 状态类型，"hr"（心率BCG状态）或 "resp"（呼吸BCG状态）
            title: 图表标题，None时按状态类型自动生成

        说明：
            1. 按连续相同状态合并后填底色，step 线与底色完全对齐；
            2. 相邻采样间隔超过 gap_threshold 秒时视为"数据断开"，
               断开处留白不填底色，避免把前后不同时间段用同一状态色强行连上；
            3. 短暂状态（即使只持续 1 个采样点）也会用对应的颜色显示出来，
               不做任何平滑或合并，按算法实际输出原样体现；
            4. Y 轴刻度按标准枚举与数据中实际出现的状态值动态生成，
               算法返回标准枚举之外的值以灰色"未知(x)"显示，避免图表被裁剪。
        """
        if not status_list:
            self.log_info("BCG状态数据为空，跳过绘图")
            return

        GAP_THRESHOLD = 30  # 超过此秒数视为数据断开

        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        pairs = sorted(zip(timestamp_list, status_list), key=lambda p: p[0])
        ts_sorted = [ts for ts, _ in pairs]
        status_sorted = [v for _, v in pairs]
        n = len(ts_sorted)

        # 估算采样间隔（取前 10 个间隔的中位数）
        raw_intervals = [ts_sorted[i+1] - ts_sorted[i] for i in range(min(10, n-1))]
        sample_interval = float(np.median(raw_intervals)) if raw_intervals else 1.0

        # 动态补充配色与标签
        color_map, label_map = self._get_status_maps(status_type)
        all_status = sorted(set(label_map) | set(status_sorted))
        for s in all_status:
            if s not in color_map:
                color_map[s] = "#95a5a6"  # 未知状态统一灰色（稍深以区别断开留白）
                label_map[s] = f"未知({s})"

        # 将状态按连续相同值合并成段，并识别数据断开
        # 每段: (t0_timestamp, t1_timestamp, status)
        segments = []
        gaps = []  # 数据断开段: (gap_start, gap_end)
        i = 0
        while i < n:
            j = i
            while j < n and status_sorted[j] == status_sorted[i] and (j == i or ts_sorted[j] - ts_sorted[j-1] <= GAP_THRESHOLD):
                j += 1
            # 段时间范围: 从 ts[i] 到 ts[j-1] + 一个采样间隔（让底色延伸到下一个状态开始）
            seg_t0 = datetime.fromtimestamp(ts_sorted[i])
            seg_t1 = datetime.fromtimestamp(ts_sorted[j-1] + sample_interval)
            segments.append((seg_t0, seg_t1, status_sorted[i]))
            i = j

        # 识别数据断开：相邻两个采样点间隔 > GAP_THRESHOLD
        for k in range(n - 1):
            if ts_sorted[k+1] - ts_sorted[k] > GAP_THRESHOLD:
                gaps.append((datetime.fromtimestamp(ts_sorted[k]),
                             datetime.fromtimestamp(ts_sorted[k+1])))

        fig, ax = plt.subplots(figsize=(24, 4))

        # 先画数据断开处的留白（浅灰色），明确告诉读图者这段时间没有数据
        gap_color = "#ecf0f1"
        for g0, g1 in gaps:
            ax.axvspan(g0, g1, facecolor=gap_color, alpha=0.65, zorder=0)

        # 画状态底色（每段一个 axvspan，alpha 稍高保证短暂状态也可见）
        for seg_t0, seg_t1, s in segments:
            color = color_map.get(s, "#ffffff")
            ax.axvspan(seg_t0, seg_t1, facecolor=color, alpha=0.65, zorder=1)

        # 画阶梯线（与底色段完全对齐：where='post' + 每段末尾的时间点）
        # 构造 step 用的 x/y：每个状态段贡献两个点 [t0, s] 和 [t1, s]
        step_x = []
        step_y = []
        for seg_t0, seg_t1, s in segments:
            step_x.append(seg_t0)
            step_y.append(s)
            step_x.append(seg_t1)
            step_y.append(s)
        ax.step(step_x, step_y, where="post", linewidth=1.6, color="#2c3e50", zorder=5)

        # 在实际采样点位置画小圆点，明确告诉读图者"这些是真实数据点位置"
        dot_times = [datetime.fromtimestamp(ts) for ts in ts_sorted]
        ax.scatter(dot_times, status_sorted, s=14, color="#2c3e50", zorder=6, alpha=0.7)

        ax.set_yticks(all_status)
        ax.set_yticklabels([label_map[s] for s in all_status])
        ax.set_ylim(min(all_status) - 0.5, max(all_status) + 0.5)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
        fig.autofmt_xdate()

        if title is None:
            title = "BCG心率活动状态图" if status_type == "hr" else "BCG呼吸状态图"
        ax.set_title(title, fontsize=14)
        ax.set_xlabel("时间")
        ax.set_ylabel("状态")
        ax.grid(axis="x", alpha=0.3)

        legend_elements = [Patch(facecolor=color_map[k], label=label_map[k]) for k in all_status]
        if gaps:
            legend_elements.append(Patch(facecolor=gap_color, label="数据缺失/断开"))
        ax.legend(handles=legend_elements, loc="upper right")

        plt.tight_layout()

        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            self.log_info(f"BCG状态图已保存至: {save_path}")

        plt.close()

    def assert_bcg_status_result(self, status_list, timestamp_list, status_type="hr"):
        """
        断言BCG状态结果有效性

        Args:
            status_list: 状态值列表
            timestamp_list: 对应的时间戳列表
            status_type: 状态类型，"hr"（心率BCG状态，有效范围[0,4]）或 "resp"（呼吸BCG状态，有效范围[0,2]）

        Returns:
            tuple: (is_pass, msg) - (是否通过, 错误信息)

        判断规则：
            1. 状态列表不为空
            2. 所有状态值在有效枚举范围内
        """
        if not status_list:
            return False, "BCG状态结果为空"

        if status_type == "resp":
            valid_min, valid_max = 0, 2
            type_desc = "呼吸BCG状态"
        else:
            valid_min, valid_max = 0, 4
            type_desc = "心率BCG状态"

        for status in status_list:
            if not (valid_min <= status <= valid_max):
                return False, f"{type_desc}值 {status} 超出有效范围 [{valid_min}, {valid_max}]"
        return True, None
