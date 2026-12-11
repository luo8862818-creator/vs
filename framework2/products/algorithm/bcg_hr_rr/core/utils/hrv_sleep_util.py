"""
HRV和睡眠阶段数据处理工具模块
提供HRV/睡眠阶段结果绘图和断言等工具函数和工具类

主要功能：
1. 图表绘制：绘制HRV SDNN趋势图、睡眠分期Hypnogram图
2. 结果断言：断言HRV结果(SDNN数量>0且值在合理范围内)、睡眠阶段结果(数量>0且值在[1,4]范围内)
"""
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

import numpy as np
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

from core.utils.logger import Logger


class HrvSleepUtil(Logger):
    """
    HRV和睡眠阶段数据处理工具类（带自动日志）

    继承自 Logger，自动记录所有方法调用和返回值
    提供HRV SDNN值和睡眠分期结果的绘图功能，以及结果有效性断言
    """

    # 睡眠阶段配色映射
    STAGE_COLOR_MAP = {
        1: "#f5b7b1",  # 清醒
        2: "#85c1e9",  # REM快速眼动
        3: "#82e0aa",  # 浅睡
        4: "#a569bd"   # 深睡
    }

    # 睡眠阶段文字映射
    STAGE_LABEL_MAP = {
        1: "清醒",
        2: "快速眼动REM",
        3: "浅睡",
        4: "深睡"
    }

    def __init__(self, log_file: str = "logs/hrv_sleep_util.log", log_level: str = "INFO", log_mode: str = "simple"):
        """
        初始化工具类

        Args:
            log_file: 日志文件路径
            log_level: 日志级别
            log_mode: 日志模式
        """
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode)

    def plot_hrv(self, sdnn_list, timestamp_list, save_path=None):
        """
        绘制HRV SDNN趋势图

        Args:
            sdnn_list: SDNN值列表
            timestamp_list: 对应的时间戳列表
            save_path: 图片保存路径，None表示不保存

        说明：
            以时间戳为X轴绘制SDNN散点趋势图
            图表包含标题、轴标签、网格线和自动日期格式化
        """
        if not sdnn_list:
            self.log_info("SDNN数据为空，跳过绘图")
            return

        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        pairs = sorted(zip(timestamp_list, sdnn_list), key=lambda p: p[0])
        times = [datetime.fromtimestamp(ts) for ts, _ in pairs]
        sdnn_sorted = [v for _, v in pairs]

        fig, ax = plt.subplots(figsize=(24, 6))
        ax.plot(times, sdnn_sorted, "*", markersize=4, color="#2c3e50")
        ax.set_title("HRV SDNN趋势图", fontsize=14)
        ax.set_xlabel("时间")
        ax.set_ylabel("SDNN (ms)")
        ax.grid(True, alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        fig.autofmt_xdate()

        plt.tight_layout()

        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            self.log_info(f"HRV图表已保存至: {save_path}")

        plt.close()

    def plot_sleep_stage(self, stage_list, timestamp_list, save_path=None):
        """
        绘制睡眠分期Hypnogram图

        Args:
            stage_list: 睡眠阶段值列表（1-4）
            timestamp_list: 对应的时间戳列表
            save_path: 图片保存路径，None表示不保存

        说明：
            绘制带分段底色的睡眠分期阶梯图
            睡眠阶段值：1-清醒、2-REM、3-浅睡、4-深睡
            每个时间段以对应颜色填充背景，叠加阶梯轮廓线
            Y轴刻度按标准枚举(1-4)与数据中实际出现的阶段值动态生成，
            算法返回标准枚举之外的值时以灰色“未知(x)”显示，避免图表被裁剪
        """
        if not stage_list:
            self.log_info("睡眠阶段数据为空，跳过绘图")
            return

        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        pairs = sorted(zip(timestamp_list, stage_list), key=lambda p: p[0])
        times = [datetime.fromtimestamp(ts) for ts, _ in pairs]
        stage_sorted = [v for _, v in pairs]

        # 动态补充配色与标签：兼容算法返回的超出标准枚举的阶段值
        color_map = dict(self.STAGE_COLOR_MAP)
        label_map = dict(self.STAGE_LABEL_MAP)
        all_stages = sorted(set(label_map) | set(stage_sorted))
        for s in all_stages:
            if s not in color_map:
                color_map[s] = "#d5d8dc"  # 未知阶段统一灰色
                label_map[s] = f"未知({s})"

        fig, ax = plt.subplots(figsize=(24, 4))

        # 填充每个时间段底色
        for i, s in enumerate(stage_sorted):
            t0 = times[i]
            t1 = times[i + 1] if i < len(times) - 1 else t0
            color = color_map.get(s, "#ffffff")
            ax.axvspan(t0, t1, facecolor=color, alpha=0.55)

        # 绘制阶梯轮廓线
        ax.step(times, stage_sorted, where="post", linewidth=2.2, color="#2c3e50", zorder=10)

        ax.set_yticks(all_stages)
        ax.set_yticklabels([label_map[s] for s in all_stages])
        ax.set_ylim(min(all_stages) - 0.5, max(all_stages) + 0.5)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=30))
        fig.autofmt_xdate()

        ax.set_title("Hypnogram 睡眠分期图", fontsize=14)
        ax.set_xlabel("时间")
        ax.set_ylabel("睡眠阶段")
        ax.grid(axis="x", alpha=0.3)

        legend_elements = [Patch(facecolor=color_map[k], label=label_map[k]) for k in all_stages]
        ax.legend(handles=legend_elements, loc="upper right")

        plt.tight_layout()

        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            self.log_info(f"睡眠分期图已保存至: {save_path}")

        plt.close()

    def assert_hrv_result(self, sdnn_list, timestamp_list):
        """
        断言HRV结果有效性

        Args:
            sdnn_list: SDNN值列表
            timestamp_list: 对应的时间戳列表

        Returns:
            tuple: (is_pass, msg) - (是否通过, 错误信息)

        判断规则：
            1. SDNN列表不为空
            2. 所有SDNN值在合理范围 (0, 500] ms内
        """
        if not sdnn_list:
            return False, "HRV结果为空，无有效SDNN数据"
        for sdnn in sdnn_list:
            if not (0 < sdnn <= 500):
                return False, f"SDNN值 {sdnn} 超出合理范围 (0, 500]"
        return True, None

    def assert_sleep_stage_result(self, stage_list, timestamp_list):
        """
        断言睡眠阶段结果有效性

        Args:
            stage_list: 睡眠阶段值列表
            timestamp_list: 对应的时间戳列表

        Returns:
            tuple: (is_pass, msg) - (是否通过, 错误信息)

        判断规则：
            1. 睡眠阶段列表不为空
            2. 所有睡眠阶段值在有效范围 [1, 4] 内
        """
        if not stage_list:
            return False, "睡眠阶段结果为空"
        for stage in stage_list:
            if not (1 <= stage <= 4):
                return False, f"睡眠阶段值 {stage} 超出有效范围 [1, 4]"
        return True, None
