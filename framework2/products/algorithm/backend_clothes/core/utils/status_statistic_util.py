# -*- coding: utf-8 -*-
"""
状态统计工具模块
提供状态统计数据断言、绘图等工具函数
"""
import os
import sys
from datetime import datetime

# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger

# 预加载 matplotlib（必须在 DLL 操作前完成导入）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False


OUTPUT_DIR = os.path.join(project_root, "output")


class StatusStatisticUtil(Logger):
    """
    状态统计工具类（带自动日志）
    
    继承自 Logger，自动记录所有方法调用和返回值
    """
    
    def __init__(self, log_file: str = "logs/status_statistic_util.log", log_level: str = "INFO", log_mode: str = "simple", enable_file_log: bool = False):
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode, enable_file_log=enable_file_log)
        self._auto_log_disabled = True
    
    def get_status_text(self, status: int) -> str:
        """
        将状态数字转换为文字描述
        
        :param status: 状态值 (0=安静, 1=活跃)
        :return: 状态文字描述
        """
        return '安静' if status == 0 else '活跃'
    
    def assert_status_statistic(self, status_data, expected_status) -> tuple:
        """
        断言状态统计结果中预期状态的时长占比是否最大
        
        :param status_data: StatusStatisticData 对象（算法返回的结果）
        :param expected_status: 预期状态值，支持以下格式：
            - 数字: 0 或 1
            - 文字: "安静" 或 "活跃"
        :return: 元组 (是否通过, 误差详情字符串)
        """
        try:
            full_result = status_data.show_status_info()

            # 统一预期值为数字
            if isinstance(expected_status, (int, float)):
                expected_val = int(expected_status)
            else:
                expected_val = 0 if str(expected_status) == "安静" else 1
            expected_text = self.get_status_text(expected_val)

            # 统计各状态的总时长（毫秒）
            quiet_duration = 0
            active_duration = 0
            segments = status_data.segments
            for seg in segments:
                dur = seg.ed - seg.st
                if seg.status == 0:
                    quiet_duration += dur
                else:
                    active_duration += dur

            total_duration = quiet_duration + active_duration
            quiet_min = quiet_duration / 60000.0
            active_min = active_duration / 60000.0

            if total_duration > 0:
                quiet_ratio = quiet_duration / total_duration
                active_ratio = active_duration / total_duration
            else:
                quiet_ratio = 0.0
                active_ratio = 0.0

            # 判定预期状态是否占主导（时长占比 > 对方）
            if expected_val == 0:
                result = quiet_duration > active_duration
            else:
                result = active_duration > quiet_duration

            dominant_text = "安静" if quiet_duration > active_duration else "活跃"
            actual_text = dominant_text

            error_detail = f"""【状态统计断言 - 时长占比】
整段结果:
{full_result}

各状态时长统计:
  安静: {quiet_min:.1f} 分钟 (占比 {quiet_ratio*100:.1f}%)
  活跃: {active_min:.1f} 分钟 (占比 {active_ratio*100:.1f}%)
  总时长: {total_duration/60000.0:.1f} 分钟

预期占主导状态: {expected_text}
实际占主导状态: {actual_text}
综合结果: {'通过' if result else '失败'}"""

            self.log_info(error_detail)
            return result, error_detail

        except Exception as e:
            error_detail = f"状态统计断言异常: {str(e)}"
            self.log_error(error_detail)
            return False, error_detail

    def plot_status(self, status_data, save_path=None, title=None):
        """
        绘制状态统计图并保存到 output 目录。

        :param status_data: StatusStatisticData 对象或对象列表
        :param save_path:   保存路径（可选，默认 output/status_statistic_时间戳.png）
        :param title:       图表标题（可选，自动生成）
        :return:            保存的文件路径
        """
        # matplotlib 已在模块级预加载，避免 DLL 后导入崩溃

        # 支持单个对象或列表
        if not isinstance(status_data, list):
            status_list = [status_data]
        else:
            status_list = status_data

        if not status_list:
            print("[plot_status] status_list 为空，返回 None")
            return None

        print(f"[plot_status] 待绘制 {len(status_list)} 个状态数据，OUTPUT_DIR={OUTPUT_DIR}")

        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # 提取各段状态信息（StatusStatisticData 含 .segments 列表时展开所有段）
        segments = []
        for s in status_list:
            if hasattr(s, 'segments') and isinstance(s.segments, list) and s.segments:
                for seg in s.segments:
                    st_sec = seg.st / 1000
                    ed_sec = seg.ed / 1000
                    status_val = seg.status
                    status_txt = seg.status_text
                    segments.append({
                        'st': st_sec,
                        'ed': ed_sec,
                        'status': status_val,
                        'status_text': status_txt
                    })
            else:
                st_sec = s.st / 1000
                ed_sec = s.ed / 1000
                status_val = s.status
                status_txt = s.status_text
                segments.append({
                    'st': st_sec,
                    'ed': ed_sec,
                    'status': status_val,
                    'status_text': status_txt
                })

        segments.sort(key=lambda x: x['st'])

        # 创建图表
        fig, ax = plt.subplots(figsize=(max(10, len(segments) * 0.8), 4))

        for seg in segments:
            color = '#2196F3' if seg['status'] == 0 else '#FF9800'
            duration = seg['ed'] - seg['st']
            ax.broken_barh(
                [(seg['st'], duration)],
                (seg['status'] - 0.15, 0.3),
                facecolors=color,
                edgecolors='white',
                linewidth=0.5
            )

            mid_ts = seg['st'] + duration / 2
            ax.text(
                mid_ts, seg['status'],
                seg['status_text'],
                ha='center', va='center',
                fontsize=8, color='white', fontweight='bold'
            )

        # 设置坐标轴
        all_times = [seg['st'] for seg in segments] + [seg['ed'] for seg in segments]
        t_min = min(all_times)
        t_max = max(all_times)
        padding = (t_max - t_min) * 0.05 if t_max > t_min else 60
        ax.set_xlim(t_min - padding, t_max + padding)
        ax.set_ylim(-0.5, 1.5)
        ax.set_yticks([0, 1])
        ax.set_yticklabels(['安静', '活跃'])
        ax.set_xticks(all_times)

        # 时间标签
        time_labels = []
        for t in all_times:
            dt = datetime.fromtimestamp(t)
            if t_max - t_min > 86400:
                time_labels.append(dt.strftime('%m-%d %H:%M'))
            else:
                time_labels.append(dt.strftime('%H:%M:%S'))

        ax.set_xticklabels(time_labels, rotation=45, ha='right', fontsize=8)

        # 标题和标签
        if title is None:
            st_dt = datetime.fromtimestamp(segments[0]['st'])
            title = f"状态统计 - {st_dt.strftime('%Y-%m-%d %H:%M')}"
        ax.set_xlabel('时间')
        ax.set_ylabel('状态')
        ax.set_title(title)
        ax.grid(True, alpha=0.3, axis='x')

        # 统计信息文本
        quiet_count = sum(1 for s in segments if s['status'] == 0)
        active_count = sum(1 for s in segments if s['status'] == 1)
        quiet_duration = sum(s['ed'] - s['st'] for s in segments if s['status'] == 0)
        active_duration = sum(s['ed'] - s['st'] for s in segments if s['status'] == 1)
        total_duration = sum(s['ed'] - s['st'] for s in segments)

        stats_text = f"共 {len(segments)} 段"
        stats_text += f"\n安静: {quiet_count}段 ({quiet_duration/60:.1f}分钟) | 活跃: {active_count}段 ({active_duration/60:.1f}分钟)"
        stats_text += f"\n总时长: {total_duration/60:.1f}分钟"

        ax.text(0.02, 0.02, stats_text, transform=ax.transAxes,
                fontsize=7, verticalalignment='bottom',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        plt.tight_layout()

        # 保存图表
        if save_path is None:
            ts_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(OUTPUT_DIR, f"status_statistic_{ts_str}.png")

        print(f"[plot_status] 保存图表到: {save_path}")
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # 验证保存
        if os.path.exists(save_path):
            size = os.path.getsize(save_path)
            print(f"[plot_status] 图表已保存: {save_path} (大小: {size} bytes)")
        else:
            print(f"[plot_status] 保存失败，文件不存在: {save_path}")

        return save_path


if __name__ == "__main__":
    util = StatusStatisticUtil()
    print(f"状态 0 -> {util.get_status_text(0)}")
    print(f"状态 1 -> {util.get_status_text(1)}")