# -*- coding: utf-8 -*-
"""
疲劳压力指数工具模块
提供疲劳压力指数随时间变化趋势图绘制及断言等共用工具函数
两种业务（疲劳/压力）共用此工具类
"""
import os
import sys
import time
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from datetime import datetime
from core.utils.logger import Logger

# 预加载 matplotlib（必须在 DLL 操作前完成导入，避免 DLL 后导入崩溃）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = os.path.join(project_root, "output")


class FatiguePressureUtil(Logger):
    """
    疲劳压力指数工具类（带自动日志）

    继承自 Logger，自动记录所有方法调用和返回值
    提供随时间变化的疲劳指数/压力指数变化图绘制功能，两种业务共用
    """

    INDEX_TYPE_FATIGUE = 'fatigue'   # 疲劳指数
    INDEX_TYPE_PRESSURE = 'pressure'  # 压力指数

    def __init__(self, log_file: str = "logs/fatigue_pressure_util.log", log_level: str = "INFO", log_mode: str = "simple", enable_file_log: bool = False):
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode, enable_file_log=enable_file_log)
        # 工具类方法在 DLL 调用后执行时，禁用自动日志避免回调崩溃
        self._auto_log_disabled = True

    def ts_to_datetime(self, ts):
        """时间戳转日期"""
        if ts is None or ts <= 0:
            return "未知"
        try:
            n = time.localtime(ts / 1000)
            return time.strftime("%Y-%m-%d %H:%M:%S", n)
        except Exception:
            return "无效时间"

    def plot_index_trend(self, index_data, save_path=None, title=None):
        """
        绘制随时间变化的指数变化图并保存到 output 目录

        :param index_data: FatiguePressureData 对象
        :param save_path: 保存路径（可选，默认 output/<type>_trend_时间戳.png）
        :param title: 图表标题（可选，自动生成）
        :return: 保存的文件路径，无有效数据时返回 None
        """
        # matplotlib 已在模块级预加载，避免 DLL 后导入崩溃

        if index_data is None or not index_data.values:
            self.log_info("无有效指数数据，跳过绘图")
            return None

        values = index_data.values
        timestamps = index_data.timestamps
        index_type = index_data.index_type

        # 类型映射
        type_names = {
            self.INDEX_TYPE_FATIGUE: '疲劳指数',
            self.INDEX_TYPE_PRESSURE: '压力指数'
        }
        type_colors = {
            self.INDEX_TYPE_FATIGUE: '#FF7043',
            self.INDEX_TYPE_PRESSURE: '#1976D2'
        }

        type_name = type_names.get(index_type, '指数')
        line_color = type_colors.get(index_type, '#1976D2')

        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # 转换为秒
        x_seconds = [ts / 1000.0 for ts in timestamps]

        # 创建图表
        fig, ax = plt.subplots(figsize=(14, 5))

        ax.plot(x_seconds, values, marker='o', linestyle='-', color=line_color,
                linewidth=2, markersize=6, label=type_name)

        # 填充区域
        ax.fill_between(x_seconds, values, alpha=0.2, color=line_color)

        # 标注每个数据点数值
        for x, y in zip(x_seconds, values):
            ax.annotate(f'{y}', xy=(x, y), xytext=(0, 8),
                        textcoords='offset points', ha='center', fontsize=8,
                        color=line_color)

        # 坐标轴范围
        t_min = min(x_seconds)
        t_max = max(x_seconds)
        padding = (t_max - t_min) * 0.05 if t_max > t_min else 60
        ax.set_xlim(t_min - padding, t_max + padding)

        y_min = min(values)
        y_max = max(values)
        y_padding = (y_max - y_min) * 0.15 if y_max > y_min else 5
        ax.set_ylim(max(0, y_min - y_padding), y_max + y_padding)

        # X 轴时间标签
        num_ticks = min(8, max(len(values), 2))
        tick_positions = [t_min + i * (t_max - t_min) / max(num_ticks - 1, 1) for i in range(num_ticks)]
        ax.set_xticks(tick_positions)
        time_labels = []
        for t in tick_positions:
            dt = datetime.fromtimestamp(t)
            if (t_max - t_min) > 86400:
                time_labels.append(dt.strftime('%m-%d %H:%M'))
            else:
                time_labels.append(dt.strftime('%H:%M:%S'))
        ax.set_xticklabels(time_labels, rotation=45, ha='right', fontsize=8)

        # 标题和标签
        if title is None:
            start_dt = datetime.fromtimestamp(t_min).strftime('%Y-%m-%d %H:%M:%S')
            title = f"{type_name}变化图 - {start_dt}"
        ax.set_xlabel('时间')
        ax.set_ylabel(type_name)
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', fontsize=8)

        # 统计信息文本
        stats_text = f"数据点数: {len(values)}\n"
        stats_text += f"最小值: {min(values)}\n"
        stats_text += f"最大值: {max(values)}\n"
        stats_text += f"平均值: {sum(values) / len(values):.2f}\n"
        stats_text += f"起始时间: {self.ts_to_datetime(timestamps[0])}\n"
        stats_text += f"结束时间: {self.ts_to_datetime(timestamps[-1])}"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
                fontsize=8, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

        plt.tight_layout()

        # 保存图表
        if save_path is None:
            # 包含微秒避免同秒多图冲突
            ts_str = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            save_path = os.path.join(OUTPUT_DIR, f"{index_type}_trend_{ts_str}.png")

        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        self.log_info(f"{type_name}变化图已保存: {save_path}")
        return save_path

    def assert_index_in_range(self, index_data, min_val, max_val):
        """
        断言指数列表中所有值均在 [min_val, max_val] 范围内

        :param index_data: FatiguePressureData 对象
        :param min_val: 最小允许值
        :param max_val: 最大允许值
        :return: 元组 (是否通过, 验证详情字符串)
        """
        try:
            values = index_data.values
            type_name = index_data.index_type_text

            if not values:
                error_detail = f"【{type_name}范围断言】无数据"
                self.log_warning(error_detail)
                return False, error_detail

            out_of_range = [(i, v) for i, v in enumerate(values) if v < min_val or v > max_val]
            result = len(out_of_range) == 0

            lines = [f"【{type_name}范围断言】"]
            lines.append(f"预期范围: [{min_val}, {max_val}]")
            lines.append(f"实际最小值: {min(values)} | 最大值: {max(values)} | 平均值: {sum(values) / len(values):.2f}")
            if out_of_range:
                lines.append(f"超出范围的数据点: {len(out_of_range)}")
                for idx, v in out_of_range[:10]:
                    lines.append(f"  点{idx + 1}: {v}")
                if len(out_of_range) > 10:
                    lines.append(f"  ... 共 {len(out_of_range)} 个")
            lines.append(f"综合结果: {'通过' if result else '失败'}")

            error_detail = "\n".join(lines)
            self.log_info(error_detail)
            return result, error_detail

        except Exception as e:
            error_detail = f"{type_name if 'type_name' in dir() else '指数'}范围断言异常: {str(e)}"
            self.log_error(error_detail)
            return False, error_detail


if __name__ == "__main__":
    util = FatiguePressureUtil()
    print(f"疲劳指数类型: {util.INDEX_TYPE_FATIGUE}")
    print(f"压力指数类型: {util.INDEX_TYPE_PRESSURE}")
