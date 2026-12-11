# -*- coding: utf-8 -*-
"""
睡眠数据处理工具模块
提供睡眠数据读取、时间格式化等工具函数和工具类
"""
import os
import sys
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

import csv
import time
from typing import Dict, List, Any
from datetime import datetime
import numpy as np
from core.utils.logger import Logger

# 预加载 matplotlib（必须在 DLL 操作前完成导入，避免 DLL 后导入崩溃）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = os.path.join(project_root, "output")


class SleepUtil(Logger):
    """
    睡眠数据处理工具类（带自动日志）
    
    继承自 Logger，自动记录所有方法调用和返回值
    """
    
    def __init__(self, log_file: str = "logs/sleep_util.log", log_level: str = "INFO", log_mode: str = "simple", enable_file_log: bool = True):
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode, enable_file_log=enable_file_log)
    
    def read_tag_data(self, filename):
        with open(filename, 'r') as f:
            data = f.readlines()

        # 动态检测是否有表头：若第一行第一列不是数字，则跳过
        if data:
            first_line = data[0].strip().split()
            try:
                int(first_line[0])
            except (ValueError, IndexError):
                data = data[1:]

        info = {
            'ts': [],
            'date': [],
            'status': [],
            'temp': [],
            'humi': [],
            'stage': [],
            'turn_over_num': [],
            'steps': [],
            'awake_num': [],
            'body_move_num': []
        }

        for line in data:
            line = line.strip().split()
            ts = int(line[0])
            date = line[1] + ' ' + line[2]
            status = int(line[3])
            temp = float(line[4])
            humi = int(line[5])
            stage = int(line[6])
            turn_over_num = int(line[7])
            steps = int(line[8])
            awake_num = int(line[9])
            body_move_num = int(line[10])

            info['ts'].append(ts)
            info['date'].append(date)
            info['status'].append(status)
            info['temp'].append(temp)
            info['humi'].append(humi)
            info['stage'].append(stage)
            info['turn_over_num'].append(turn_over_num)
            info['steps'].append(steps)
            info['awake_num'].append(awake_num)
            info['body_move_num'].append(body_move_num)
        return info

    def read_tag_data_for_csv(self, filename):
        with open(filename, 'r') as f:
            data = f.readlines()[1:]

        info = {
            'ts': [],
            'date': [],
            'status': [],
            'temp': [],
            'humi': [],
            'stage': [],
            'turn_over_num': [],
            'steps': [],
            'awake_num': [],
            'body_move_num': []
        }

        for line in data:
            line = line.strip().split(',')
            ts = int(line[0])
            date = line[1]
            status = int(line[2])
            temp = float(line[3])
            humi = int(line[4])
            stage = int(line[5])
            turn_over_num = int(line[6])
            steps = int(line[7])
            awake_num = int(line[8])
            body_move_num = int(line[9])

            info['ts'].append(ts)
            info['date'].append(date)
            info['status'].append(status)
            info['temp'].append(temp)
            info['humi'].append(humi)
            info['stage'].append(stage)
            info['turn_over_num'].append(turn_over_num)
            info['steps'].append(steps)
            info['awake_num'].append(awake_num)
            info['body_move_num'].append(body_move_num)
        return info

    def ts_to_datetime(self, ts):
        """
            时间戳转日期
        """
        if ts is None or ts <= 0:
            return "未知"
        try:
            n = time.localtime(ts / 1000)
            return time.strftime("%Y-%m-%d %H:%M:%S", n)
        except Exception:
            return "无效时间"

    def read_mattress_data(self, filename):
        with open(filename, 'r') as f:
            # 读取非空行，去除首尾空白
            lines = [line.strip() for line in f if line.strip()]
    
        if not lines:
            return []

        # 判断第一行是否为标题：尝试将每个逗号分隔的字段转为浮点数
        first_parts = [p.strip() for p in lines[0].split(',')]
        is_header = False
        try:
            for p in first_parts:
                float(p)          # 全部能转则说明是数据行，否则抛出异常
        except ValueError:
            is_header = True      # 存在非数值字段，视为标题行

        start_idx = 1 if is_header else 0
        mattress_info = []

        for i in range(start_idx, len(lines)):
            parts = [p.strip() for p in lines[i].split(',')]
            if len(parts) != 9:
                # 仅处理9列数据，列数不符则跳过（可根据需要改为抛出异常）
                continue

            try:
                ts = int(float(parts[0])) * 1000          # 时间戳转毫秒
                hr = int(float(parts[2]))                 # 心率
                resp = int(float(parts[3]))               # 呼吸
                quality = int(float(parts[4]))            # 质量
                quiet_percent = int(float(parts[5]))      # 安静百分比
                body_move_percent = int(float(parts[6]))  # 移动百分比
                hr_std = int(float(parts[7]))             # P1 作为 hr_std
                resp_std = int(float(parts[8]))           # P2 作为 resp_std
            except (ValueError, IndexError):
                # 转换失败则跳过该行（容错处理）
                continue

            mattress_info.append({
                'ts': ts,
                'hr': hr,
                'resp': resp,
                'quality': quality,
                'quiet_percent': quiet_percent,
                'body_move_percent': body_move_percent,
                'hr_std': hr_std,
                'resp_std': resp_std
            })

        return mattress_info
    
    def get_bedtime_and_wakeup_info(self, filename):
        """
        获取文件名的睡眠时间信息
        
        :param filename: 文件名 格式为"zxy_20251211_4852001d0100_start_ts=1765473180-end_ts=1765497300.csv"
        :return: 睡眠时间信息字典，包含 bedtime(入睡时间) 和 wakeup(睡醒时间)
        """
        import re
        
        # 从文件名中提取 start_ts 和 end_ts（文件名中的时间戳是秒单位）
        start_ts_match = re.search(r'start_ts=(\d+)', filename)
        end_ts_match = re.search(r'end_ts=(\d+)', filename)
        
        # 文件名中的时间戳是秒，需要转换为毫秒
        start_ts = int(start_ts_match.group(1)) * 1000 if start_ts_match else 0
        end_ts = int(end_ts_match.group(1)) * 1000 if end_ts_match else 0
        
        info = {
            'bedtime': self.ts_to_datetime(start_ts),
            'wakeup': self.ts_to_datetime(end_ts)
        }
        return info
    
    def assert_bedtime_and_wakeup(self, actual_info, alg_info):
        """
        断言文件名的睡眠时间信息是否在误差允许内
        
        :param actual_info: 实际睡眠时间信息字典，包含 bedtime(入睡时间) 和 wakeup(睡醒时间)
        :param alg_info: 算法睡眠时间信息，必须是 SleepData 对象
        :return: 元组 (是否通过, 入睡时间误差(分钟), 清醒时间误差(分钟), 误差详情字符串)
        """
        import datetime
        
        # 误差允许范围：30分钟（秒）
        error_threshold = 30 * 60
        
        # 初始化误差变量，确保即使异常也能输出
        bedtime_diff = 0
        wakeup_diff = 0
        
        try:
            # 提取实际时间（从 get_bedtime_and_wakeup_info 返回的字典）
            actual_bedtime = actual_info.get('bedtime', '')
            actual_wakeup = actual_info.get('wakeup', '')
            
            # 提取算法时间（alg_info 必须是 SleepData 对象）
            alg_bedtime = self.ts_to_datetime(alg_info.sleep_info.sleep_ts)
            alg_wakeup = self.ts_to_datetime(alg_info.sleep_info.awake_ts)
            
            # 检查时间是否有效
            if not all([actual_bedtime, actual_wakeup, alg_bedtime, alg_wakeup]):
                error_detail = f"缺少必要的时间信息: actual_info={actual_info}, alg_info={alg_info}"
                self.log_warning(error_detail)
                return False, 0, 0, error_detail
            
            # 转换为datetime对象
            actual_bedtime_dt = datetime.datetime.strptime(actual_bedtime, '%Y-%m-%d %H:%M:%S')
            actual_wakeup_dt = datetime.datetime.strptime(actual_wakeup, '%Y-%m-%d %H:%M:%S')
            alg_bedtime_dt = datetime.datetime.strptime(alg_bedtime, '%Y-%m-%d %H:%M:%S')
            alg_wakeup_dt = datetime.datetime.strptime(alg_wakeup, '%Y-%m-%d %H:%M:%S')
            
            # 计算时间差（秒）
            bedtime_diff = abs((actual_bedtime_dt - alg_bedtime_dt).total_seconds())
            wakeup_diff = abs((actual_wakeup_dt - alg_wakeup_dt).total_seconds())
            
            # 判断是否在误差范围内
            bedtime_ok = bedtime_diff <= error_threshold
            wakeup_ok = wakeup_diff <= error_threshold
            result = bedtime_ok and wakeup_ok
            
            # 构建误差详情字符串（用于终端和Allure报告）
            error_detail = f"""【睡眠时间误差统计】
实际入睡时间: {actual_bedtime}
实际清醒时间: {actual_wakeup}
算法入睡时间: {alg_bedtime}
算法清醒时间: {alg_wakeup}
入睡时间误差: {bedtime_diff/60:.2f} 分钟 (允许: {error_threshold/60} 分钟) - {'通过' if bedtime_ok else '失败'}
清醒时间误差: {wakeup_diff/60:.2f} 分钟 (允许: {error_threshold/60} 分钟) - {'通过' if wakeup_ok else '失败'}
综合结果: {'通过' if result else '失败'}"""
            
            # 输出详细误差信息（无论是否通过）
            self.log_info(error_detail)
            
            return result, bedtime_diff/60, wakeup_diff/60, error_detail
            
        except Exception as e:
            error_detail = f"断言睡眠时间失败: {str(e)}"
            if bedtime_diff > 0:
                error_detail = f"入睡时间误差: {bedtime_diff/60:.2f} 分钟\n" + error_detail
            if wakeup_diff > 0:
                error_detail = f"清醒时间误差: {wakeup_diff/60:.2f} 分钟\n" + error_detail
            self.log_error(error_detail)
            return False, bedtime_diff/60 if bedtime_diff else 0, wakeup_diff/60 if wakeup_diff else 0, error_detail
    
    def read_awake_event_data(self, filename):
        result = []
        data = np.loadtxt(filename, delimiter=',', dtype=np.float64)
        for line in data:
            ts = int(line[0])
            temp = line[1]
            humi = int(line[2])
            status = int(line[3])
            steps = int(line[4])
            intensity = int(line[5])
            realtime_intensity = int(line[6])
            result.append({
                'ts': ts, 'temp': temp, 'humi': humi, 'status': status, 'steps': steps, 'intensity': intensity, 'realtime_intensity': realtime_intensity
            })
        return result

    def get_awake_event_label(self, filename):
        """获取文件名的唤醒事件标签"""
        label = int(filename[:-4].split('_')[-1])
        return label

    def assert_awake_event(self, actual_label, alg_label):
        """断言文件名的唤醒事件标签是否正确"""
        if actual_label != alg_label:
            return False
        return True

    def assert_sleep_info_default(self, sleep_data):
        """
        断言无睡眠数据时（start_ts=0, end_ts=0），算法返回默认值
        
        默认值验证规则（实测算法返回值）：
        - 入睡时间(sleep_ts): -1 (无效)
        - 清醒时间(awake_ts): -1 (无效)
        - 睡眠时长(sleep_duration): -1
        - 睡眠得分(score): -1
        - 深睡占比(deep_percent): -1.0
        - 浅睡占比(light_percent): -1.0
        - 快速眼动占比(rem_percent): -1.0
        - 清醒次数(awake_count): -1
        - 翻身次数(turn_over_num): -1
        - 体动次数(body_movement_num): -1
        
        :param sleep_data: SleepData 对象
        :return: 元组 (是否通过, 验证详情字符串)
        """
        if sleep_data is None:
            error_detail = "睡眠信息为 None"
            self.log_error(error_detail)
            return False, error_detail
        
        info = sleep_data.sleep_info
        
        # 验证各项默认值
        checks = []
        
        # sleep_ts 应该是 -1
        sleep_ts_ok = info.sleep_ts == -1
        checks.append(f"入睡时间(sleep_ts={info.sleep_ts}): {'通过' if sleep_ts_ok else '失败(应为-1)'}")
        
        # awake_ts 应该是 -1
        awake_ts_ok = info.awake_ts == -1
        checks.append(f"清醒时间(awake_ts={info.awake_ts}): {'通过' if awake_ts_ok else '失败(应为-1)'}")
        
        # sleep_duration 应该是 -1
        duration_ok = info.sleep_duration == -1
        checks.append(f"睡眠时长(sleep_duration={info.sleep_duration}): {'通过' if duration_ok else '失败(应为-1)'}")
        
        # score 应该是 -1
        score_ok = info.score == -1
        checks.append(f"睡眠得分(score={info.score}): {'通过' if score_ok else '失败(应为-1)'}")
        
        # deep_percent 应该是 -1.0
        deep_ok = info.deep_percent == -1.0
        checks.append(f"深睡占比(deep_percent={info.deep_percent}): {'通过' if deep_ok else '失败(应为-1.0)'}")
        
        # light_percent 应该是 -1.0
        light_ok = info.light_percent == -1.0
        checks.append(f"浅睡占比(light_percent={info.light_percent}): {'通过' if light_ok else '失败(应为-1.0)'}")
        
        # rem_percent 应该是 -1.0
        rem_ok = info.rem_percent == -1.0
        checks.append(f"快速眼动占比(rem_percent={info.rem_percent}): {'通过' if rem_ok else '失败(应为-1.0)'}")
        
        # awake_count 应该是 -1
        awake_count_ok = info.awake_count == -1
        checks.append(f"清醒次数(awake_count={info.awake_count}): {'通过' if awake_count_ok else '失败(应为-1)'}")
        
        # turn_over_num 应该是 -1
        turn_over_ok = info.turn_over_num == -1
        checks.append(f"翻身次数(turn_over_num={info.turn_over_num}): {'通过' if turn_over_ok else '失败(应为-1)'}")
        
        # body_movement_num 应该是 -1
        body_move_ok = info.body_movement_num == -1
        checks.append(f"体动次数(body_movement_num={info.body_movement_num}): {'通过' if body_move_ok else '失败(应为-1)'}")
        
        # 构建详情字符串
        result = all([sleep_ts_ok, awake_ts_ok, duration_ok, score_ok, deep_ok, light_ok, rem_ok, awake_count_ok, turn_over_ok, body_move_ok])
        error_detail = f"""【无睡眠数据默认值验证】
{chr(10).join(checks)}
综合结果: {'通过' if result else '失败'}"""
        
        # 输出详情
        self.log_info(error_detail)
        
        return result, error_detail


    def plot_sleep_info(self, sleep_data, save_path=None, title=None):
        """
        绘制睡眠阶段图并保存到 output 目录

        :param sleep_data: SleepData 对象
        :param save_path: 保存路径（可选，默认 output/sleep_时间戳.png）
        :param title: 图表标题（可选，自动生成）
        :return: 保存的文件路径，无有效数据时返回 None
        """
        # matplotlib 已在模块级预加载，避免 DLL 后导入崩溃

        info = sleep_data.sleep_info

        # 无有效睡眠数据（sleep_ts <= 0 或无阶段数据）
        if info.sleep_ts is None or info.sleep_ts <= 0 or info.sleep_stage_num <= 0:
            self.log_info("无有效睡眠数据，跳过绘图")
            return None

        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # 阶段映射：0=清醒, 1=快速眼动, 2=浅睡, 3=深睡
        stage_names = ['清醒', '快速眼动', '浅睡', '深睡']
        stage_colors = ['#FF7043', '#AB47BC', '#64B5F6', '#1565C0']
        # y 轴位置：深睡在底部(0)，清醒在顶部(3)
        y_positions = {0: 3, 1: 2, 2: 1, 3: 0}

        # 提取睡眠阶段数据
        segments = []
        for i in range(info.sleep_stage_num):
            stage_info = info.sleep_stage_list[i]
            stage = stage_info.stage
            if stage not in y_positions:
                continue
            segments.append({
                'stage': stage,
                'start_sec': stage_info.start_ts / 1000.0,
                'stop_sec': stage_info.stop_ts / 1000.0,
            })

        if not segments:
            self.log_info("睡眠阶段数据为空，跳过绘图")
            return None

        # 创建图表
        fig, ax = plt.subplots(figsize=(14, 5))

        for seg in segments:
            stage = seg['stage']
            y = y_positions[stage]
            duration = seg['stop_sec'] - seg['start_sec']
            ax.broken_barh(
                [(seg['start_sec'], duration)],
                (y - 0.4, 0.8),
                facecolors=stage_colors[stage],
                edgecolors='white',
                linewidth=0.5
            )

        # 坐标轴范围
        t_min = min(s['start_sec'] for s in segments)
        t_max = max(s['stop_sec'] for s in segments)
        padding = (t_max - t_min) * 0.02 if t_max > t_min else 60
        ax.set_xlim(t_min - padding, t_max + padding)
        ax.set_ylim(-0.5, 3.5)
        ax.set_yticks([0, 1, 2, 3])
        ax.set_yticklabels(['深睡', '浅睡', '快速眼动', '清醒'])

        # X 轴时间标签
        num_ticks = min(8, max(len(segments), 2))
        tick_positions = [t_min + i * (t_max - t_min) / max(num_ticks - 1, 1) for i in range(num_ticks)]
        ax.set_xticks(tick_positions)
        time_labels = []
        for t in tick_positions:
            dt = datetime.fromtimestamp(t)
            if (t_max - t_min) > 86400:
                time_labels.append(dt.strftime('%m-%d %H:%M'))
            else:
                time_labels.append(dt.strftime('%H:%M'))
        ax.set_xticklabels(time_labels, rotation=45, ha='right', fontsize=8)

        # 标题和标签
        if title is None:
            bedtime = self.ts_to_datetime(info.sleep_ts)
            title = f"睡眠阶段图 - {bedtime} (得分: {info.score})"
        ax.set_xlabel('时间')
        ax.set_ylabel('睡眠阶段')
        ax.set_title(title)
        ax.grid(True, alpha=0.3, axis='x')

        # 统计信息文本
        stats_text = f"睡眠时长: {info.sleep_duration/1000/60:.1f} 分钟\n"
        stats_text += f"睡眠得分: {info.score} 分\n"
        stats_text += f"深睡: {info.deep_duration/1000/60:.1f}分钟 ({info.deep_percent*100:.1f}%)\n"
        stats_text += f"浅睡: {info.light_duration/1000/60:.1f}分钟 ({info.light_percent*100:.1f}%)\n"
        stats_text += f"快速眼动: {info.rem_duration/1000/60:.1f}分钟 ({info.rem_percent*100:.1f}%)\n"
        stats_text += f"清醒次数: {info.awake_count} | 翻身: {info.turn_over_num} | 体动: {info.body_movement_num}"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
                fontsize=8, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

        # 图例
        from matplotlib.patches import Patch
        legend_elements = [Patch(facecolor=stage_colors[i], label=stage_names[i]) for i in range(4)]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=8)

        plt.tight_layout()

        # 保存图表
        if save_path is None:
            ts_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            save_path = os.path.join(OUTPUT_DIR, f"sleep_{ts_str}.png")

        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        self.log_info(f"睡眠阶段图已保存: {save_path}")
        return save_path


if __name__ == "__main__":
    util = SleepUtil()
    filename = r"E:\work\V1.2.29\V1.2.29\datasets\睡眠\测试唤醒\awake_event_lie_duration_1800000_walk_duration_60000_step_max_num_None_0.txt"
    label = util.get_awake_event_label(filename)
    print(label)
    ret = util.assert_awake_event(label, 0)
    print(ret)
