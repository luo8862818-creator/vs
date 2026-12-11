"""
心率和呼吸率数据处理工具模块
提供心跳/呼吸数据读取、计算和绘图等工具函数和工具类

主要功能：
1. 数据读取：读取心率/呼吸数据文件、参考数据文件、旧版本算法数据文件
2. 数据匹配：基于时间戳匹配算法数据和参考数据
3. 指标计算：计算准确度（心率用相对误差，呼吸用绝对误差±2）、皮尔逊相关系数
4. 图表绘制：绘制算法结果与参考数据的对比图、新旧版本对比图
5. 结果断言：断言新版本算法在准确度和相关性上优于或等于旧版本
"""
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

import numpy as np
from core.utils.logger import Logger
from datetime import datetime


class HeartRespUtil(Logger):
    """
    心率和呼吸率数据处理工具类（带自动日志）
    
    继承自 Logger，自动记录所有方法调用和返回值
    主要用于心率和呼吸算法的性能评估，包括数据读取、指标计算、图表绘制等功能
    """
    
    def __init__(self, log_file: str = "logs/heart_resp_util.log", log_level: str = "INFO", log_mode: str = "simple"):
        """
        初始化工具类
        
        Args:
            log_file: 日志文件路径，默认为 "logs/heart_resp_util.log"
            log_level: 日志级别，可选 "DEBUG", "INFO", "WARNING", "ERROR"
            log_mode: 日志模式，"simple" 或 "detailed"
        """
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode)
    
    def _read_csv_file(self, file_path, cols, dtypes):
        """
        内部方法：读取CSV文件，提取指定列的数据
        
        Args:
            file_path: 文件路径
            cols: 列索引列表，None表示跳过该列，负数表示从末尾开始计数
            dtypes: 每列的数据类型转换函数列表
        
        Returns:
            列表的列表，每个子列表对应一列的数据
        
        示例：
            cols=[1, 0], dtypes=[int, int] 表示读取第0列和第1列，分别转为int
            cols=[-1, 0], dtypes=[float, int] 表示读取最后一列和第0列，分别转为float和int
        """
        try:
            if not os.path.exists(file_path):
                self.log_info(f"文件 {file_path} 不存在")
                return [[] for _ in cols]
            with open(file_path, "r") as f:
                if os.stat(file_path).st_size == 0:
                    self.log_info(f"文件 {file_path} 为空")
                    return [[] for _ in cols]
                result = [[] for _ in cols]
                for line in f:
                    parts = line.split(",")
                    max_col = max([c for c in cols if c is not None], default=0)
                    if len(parts) > max_col:
                        for i, col in enumerate(cols):
                            if col is not None:
                                result[i].append(dtypes[i](parts[col]))
                return result
        except Exception as e:
            self.log_error(f"读取文件 {file_path} 时发生错误: {e}")
            return [[] for _ in cols]
    
    def get_data_for_heart(self, file_path):
        """
        读取心率数据文件（完整数据文件）
        
        Args:
            file_path: 心率数据文件路径，格式为CSV，列包含时间戳和心率值
        
        Returns:
            (heart_values, timestamps): 心率值列表和时间戳列表
        
        说明：
            从CSV文件中读取第1列（心率值）和第0列（时间戳），均转为整数类型
        """
        result = self._read_csv_file(file_path, cols=[1, 0], dtypes=[int, int])
        return result[0], result[1]
    
    def get_ref_data_for_heart(self, file_path):
        """
        读取心率参考数据文件（Apple Watch等外部设备数据）
        
        Args:
            file_path: 参考数据文件路径，格式为CSV
        
        Returns:
            (ref_values, timestamps): 参考心率值列表和时间戳列表
        
        说明：
            从CSV文件中读取最后一列（心率值，转为float）和第0列（时间戳，转为int）
            参考数据通常来自外部设备（如Apple Watch），作为算法性能评估的基准
        """
        result = self._read_csv_file(file_path, cols=[-1, 0], dtypes=[float, int])
        return result[0], result[1]

    def get_direct_hr_result(self, file_path):
        """
        读取算法直接输出的心率结果文件（result文件，非原始BCG信号）

        文件格式：时间戳, 心率结果, 呼吸结果, ...
        第1列=心率结果，第0列=时间戳。

        Returns:
            (hr_values, timestamps): 心率结果列表和时间戳列表
        """
        result = self._read_csv_file(file_path, cols=[1, 0], dtypes=[float, int])
        return result[0], result[1]

    def get_direct_rr_result(self, file_path):
        """
        读取算法直接输出的呼吸结果文件（result文件，非原始BCG信号）

        文件格式：时间戳, 心率结果, 呼吸结果, ...
        第2列=呼吸结果，第0列=时间戳。

        Returns:
            (rr_values, timestamps): 呼吸结果列表和时间戳列表
        """
        result = self._read_csv_file(file_path, cols=[2, 0], dtypes=[float, int])
        return result[0], result[1]
    
    def get_data_for_resp(self, file_path):
        """
        读取呼吸数据文件（完整数据文件）
        
        Args:
            file_path: 呼吸数据文件路径，格式为CSV
        
        Returns:
            (heart_values, resp_values, timestamps): 心率值列表、呼吸值列表和时间戳列表
        
        说明：
            从CSV文件中读取第1列（心率值）、第2列（呼吸值）和第0列（时间戳），均转为整数类型
        """
        result = self._read_csv_file(file_path, cols=[1, 2, 0], dtypes=[int, int, int])
        return result[0], result[1], result[2]

    def get_gains(self, file_path):
        """
        读取数据文件里的增益档位列

        文件格式（5列）：时间戳, 心率BCG, 呼吸BCG, 心率增益, 呼吸增益
        倒数第二列(第3列)=心率增益，最后一列(第4列)=呼吸增益；值为-1表示未指定、用算法默认。

        Returns:
            (hr_gain, resp_gain): 心率增益、呼吸增益；读不到时返回 (-1, -1)
        """
        result = self._read_csv_file(file_path, cols=[3, 4], dtypes=[int, int])
        hr_gain = result[0][0] if result[0] else -1
        resp_gain = result[1][0] if result[1] else -1
        return hr_gain, resp_gain
    
    def get_ref_data_for_resp(self, file_path):
        """
        读取呼吸参考数据文件（外部设备数据）
        
        Args:
            file_path: 参考数据文件路径，格式为CSV
        
        Returns:
            (ref_values, timestamps): 参考呼吸值列表和时间戳列表
        
        说明：
            从CSV文件中读取最后一列（呼吸值，转为float）和第0列（时间戳，转为int）
        """
        result = self._read_csv_file(file_path, cols=[-1, 0], dtypes=[float, int])
        return result[0], result[1]

    def plot_comparison(self, alg_timestamps, alg_values, ref_timestamps, ref_values, save_path=None, title="Comparison", ylabel="Value"):
        """
        绘制算法结果与参考数据的对比图
        
        Args:
            alg_timestamps: 算法数据的时间戳列表
            alg_values: 算法数据的值列表
            ref_timestamps: 参考数据的时间戳列表
            ref_values: 参考数据的值列表
            save_path: 图片保存路径，None表示只显示不保存
            title: 图表标题
            ylabel: Y轴标签
        
        说明：
            绘图前会自动过滤掉值为 -1.0 或 255 的无效数据点
            使用蓝色实线绘制算法数据，红色虚线绘制参考数据
            Y轴范围根据有效数据的最小值和最大值自动调整，添加15%的padding
        """
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
        
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        
        filtered_alg_pairs = []
        filtered_ref_pairs = []
        
        for ts, val in zip(alg_timestamps, alg_values):
            if val is not None and abs(val - (-1.0)) >= 1e-6 and abs(val - 255.0) >= 1e-6:
                filtered_alg_pairs.append((datetime.fromtimestamp(ts), val))
        
        for ts, val in zip(ref_timestamps, ref_values):
            if val is not None and abs(val - (-1.0)) >= 1e-6 and abs(val - 255.0) >= 1e-6:
                filtered_ref_pairs.append((datetime.fromtimestamp(ts), val))
        
        # 按时间戳排序，避免参考数据未排序导致绘图时线回绕交叉
        filtered_alg_pairs.sort(key=lambda p: p[0])
        filtered_ref_pairs.sort(key=lambda p: p[0])
        
        filtered_alg_times = [p[0] for p in filtered_alg_pairs]
        filtered_alg_values = [p[1] for p in filtered_alg_pairs]
        filtered_ref_times = [p[0] for p in filtered_ref_pairs]
        filtered_ref_values = [p[1] for p in filtered_ref_pairs]
        
        all_values = []
        for values in [filtered_alg_values, filtered_ref_values]:
            if values:
                all_values.extend([v for v in values if v is not None and v >= 0])
        
        plt.figure(figsize=(24, 6))
        plt.plot(filtered_alg_times, filtered_alg_values, marker='', linestyle='-', linewidth=0.3, label='Algorithm', color='blue')
        plt.plot(filtered_ref_times, filtered_ref_values, marker='s', linestyle='--', markersize=4, linewidth=1.0, label='Reference', color='red')
        plt.title(title)
        plt.xlabel('Time')
        plt.ylabel(ylabel)
        plt.legend()
        plt.grid(True)
        
        if all_values:
            min_val = min(all_values)
            max_val = max(all_values)
            padding = (max_val - min_val) * 0.15 if max_val > min_val else 5
            plt.ylim(min_val - padding, max_val + padding)
        
        plt.gcf().autofmt_xdate()
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
        
        plt.close()

    def plot_sequence(self, values, save_path, title="Result Sequence", ylabel="Value"):
        """
        绘制算法输出的单序列折线图（不对比参考数据），复刻旧版 main.py 出图效果。

        Args:
            values: 算法逐秒输出的心率/呼吸值列表
            save_path: PNG 保存路径
            title: 图表标题
            ylabel: Y轴标签

        说明：
            - X 轴为输出点序号（每 64 帧一个输出点）
            - 自动过滤 -1.0 / 255 无效点
            - 无有效数据时返回 None，不抛异常
        """
        import matplotlib.pyplot as plt

        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        xs, ys = [], []
        for idx, v in enumerate(values):
            if v is None:
                continue
            if abs(v - (-1.0)) < 1e-6 or abs(v - 255.0) < 1e-6:
                continue
            xs.append(idx)
            ys.append(v)

        if not ys:
            self.log_warning(f"{title}: 无有效数据可画图")
            return None

        plt.figure(figsize=(10, 6))
        plt.plot(xs, ys, linewidth=1.2, marker='o', markersize=3, label=ylabel, color='blue')
        plt.title(title)
        plt.xlabel("output point index (every 64 frames)")
        plt.ylabel(ylabel)
        plt.grid(True)
        plt.legend()
        plt.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close()
        self.log_info(f"{title} 序列图已保存至: {save_path}")
        return save_path
    
    def _match_by_timestamp(self, alg_timestamps, alg_values, ref_timestamps, ref_values):
        """
        内部方法：基于时间戳匹配算法数据和参考数据
        
        匹配策略：只保留算法数据和参考数据中时间戳完全相同的数据点
        
        Args:
            alg_timestamps: 算法数据的时间戳列表
            alg_values: 算法数据的值列表
            ref_timestamps: 参考数据的时间戳列表
            ref_values: 参考数据的值列表
        
        Returns:
            (valid_alg, valid_ref, valid_timestamps): 匹配后的算法值列表、参考值列表和时间戳列表
        
        过滤规则：
            1. 时间戳必须在算法数据中存在
            2. 算法值不能为 -1.0 或 255
            3. 参考值不能为 -1.0 或 255
        
        说明：
            该方法是准确度和相关性计算的基础，确保计算使用的数据是对齐且有效的
        """
        alg_dict = {}
        for ts, val in zip(alg_timestamps, alg_values):
            alg_dict[ts] = val
        
        valid_alg = []
        valid_ref = []
        valid_timestamps = []
        
        for ts, ref_val in zip(ref_timestamps, ref_values):
            if ts in alg_dict:
                alg_val = alg_dict[ts]
                is_alg_valid = abs(alg_val - (-1.0)) >= 1e-6 and abs(alg_val - 255.0) >= 1e-6
                is_ref_valid = abs(ref_val - (-1.0)) >= 1e-6 and abs(ref_val - 255.0) >= 1e-6
                if is_alg_valid and is_ref_valid:
                    valid_alg.append(alg_val)
                    valid_ref.append(ref_val)
                    valid_timestamps.append(ts)
        
        print(f"时间戳匹配后算法数据数量: {len(ref_timestamps)}")
        filter_count = len(ref_timestamps) - len(valid_timestamps)
        if filter_count > 0:
            print(f"过滤掉 {filter_count} 个无效数据点（时间戳不匹配、-1.0 或 255）")
        
        print(f"过滤后有效数据数量: {len(valid_alg)}")
        
        return valid_alg, valid_ref, valid_timestamps
    
    def calculate_correlation(self, alg_timestamps, alg_values, ref_timestamps, ref_values, save_plot=True, title_prefix="heart_rate"):
        """
        计算算法数据与参考数据的皮尔逊相关系数
        
        Args:
            alg_timestamps: 算法数据的时间戳列表
            alg_values: 算法数据的值列表
            ref_timestamps: 参考数据的时间戳列表
            ref_values: 参考数据的值列表
            save_plot: 是否保存对比图，默认为True
            title_prefix: 标题前缀，"heart_rate" 或 "respiration"，用于生成图片文件名和图表标题
        
        Returns:
            (corr, valid_alg, valid_timestamps): 皮尔逊相关系数、匹配后的算法值列表、时间戳列表
        
        说明：
            1. 首先调用 _match_by_timestamp 进行时间戳匹配和数据过滤
            2. 使用 numpy 的 corrcoef 计算皮尔逊相关系数
            3. 相关系数范围为 [-1, 1]，绝对值越大表示相关性越强
            4. 如果有效数据不足2个，返回0.0和空列表
        """
        if not alg_timestamps or not alg_values:
            print("算法数据为空，跳过相关系数计算")
            return 0.0, [], [], None

        if not ref_timestamps or not ref_values:
            print("对标数据为空，跳过相关系数计算")
            return 0.0, [], [], None
        
        valid_alg, valid_ref, valid_timestamps = self._match_by_timestamp(alg_timestamps, alg_values, ref_timestamps, ref_values)
        
        if len(valid_alg) < 2:
            print("过滤后有效数据不足，跳过相关系数计算")
            return 0.0, [], [], None
        
        corr = np.corrcoef(valid_alg, valid_ref)[0, 1]
        print(f"皮尔逊相关系数: {corr:.4f}")

        plot_save_path = None
        if save_plot:
            run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
            first_ts_time = datetime.fromtimestamp(valid_timestamps[0]).strftime("%Y%m%d_%H%M%S") if valid_timestamps else "no_ts"
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "output")
            os.makedirs(output_dir, exist_ok=True)
            plot_save_path = os.path.join(output_dir, f"{run_time}-{first_ts_time}-{title_prefix}_comparison_corr.png")
            self.plot_comparison(alg_timestamps, alg_values, ref_timestamps, ref_values,
                                 save_path=plot_save_path, title=f'{title_prefix.capitalize()} Comparison', ylabel=f'{title_prefix.capitalize()}')
            print(f"相关性对比图已保存至: {plot_save_path}")

        return corr, valid_alg, valid_timestamps, plot_save_path
    
    def calculate_accuracy(self, alg_timestamps, alg_values, ref_timestamps, ref_values, error_threshold=0.1, save_plot=True, title_prefix="heart_rate"):
        """
        计算算法数据与参考数据的准确度
        
        Args:
            alg_timestamps: 算法数据的时间戳列表
            alg_values: 算法数据的值列表
            ref_timestamps: 参考数据的时间戳列表
            ref_values: 参考数据的值列表
            error_threshold: 心率的相对误差阈值，默认为0.1（10%），呼吸数据不使用此参数
            save_plot: 是否保存对比图，默认为True
            title_prefix: 标题前缀，"heart_rate" 或 "respiration"，用于判断使用哪种误差计算方式
        
        Returns:
            (accuracy, valid_alg, valid_ref, valid_timestamps): 准确度、匹配后的算法值列表、参考值列表、时间戳列表
        
        误差计算规则：
            - 心率（heart_rate）：使用相对误差，|alg_val - ref_val| / ref_val <= error_threshold 算准确
            - 呼吸（respiration）：使用绝对误差，|alg_val - ref_val| <= 2 算准确（即±2范围内算准确）
        
        说明：
            1. 首先调用 _match_by_timestamp 进行时间戳匹配和数据过滤
            2. 准确度 = 准确点数 / 有效数据总数
            3. 如果有效数据不足1个，返回0.0和空列表
        """
        if not alg_timestamps or not alg_values:
            print("算法数据为空，跳过准确度计算")
            return 0.0, [], [], [], None

        if not ref_timestamps or not ref_values:
            print("对标数据为空，跳过准确度计算")
            return 0.0, [], [], [], None

        valid_alg, valid_ref, valid_timestamps = self._match_by_timestamp(alg_timestamps, alg_values, ref_timestamps, ref_values)

        if len(valid_alg) < 1:
            print("过滤后有效数据不足，跳过准确度计算")
            return 0.0, [], [], [], None

        accurate_count = 0
        for alg_val, ref_val in zip(valid_alg, valid_ref):
            if title_prefix == "respiration":
                abs_error = abs(alg_val - ref_val)
                if abs_error <= 2:
                    accurate_count += 1
            else:
                if ref_val != 0:
                    error = abs(alg_val - ref_val) / ref_val
                    if error <= error_threshold:
                        accurate_count += 1
                else:
                    if alg_val == 0:
                        accurate_count += 1

        accuracy = accurate_count / len(valid_alg)
        print(f"准确度: {accuracy:.4f} ({accuracy * 100:.2f}%)")
        print(f"准确点数: {accurate_count}/{len(valid_alg)}")

        plot_save_path = None
        if save_plot:
            run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
            first_ts_time = datetime.fromtimestamp(valid_timestamps[0]).strftime("%Y%m%d_%H%M%S") if valid_timestamps else "no_ts"
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "output")
            os.makedirs(output_dir, exist_ok=True)
            plot_save_path = os.path.join(output_dir, f"{run_time}-{first_ts_time}-{title_prefix}_comparison.png")
            self.plot_comparison(alg_timestamps, alg_values, ref_timestamps, ref_values,
                                 save_path=plot_save_path, title=f'{title_prefix.capitalize()} Comparison', ylabel=f'{title_prefix.capitalize()}')
            print(f"对比图已保存至: {plot_save_path}")

        return accuracy, valid_alg, valid_ref, valid_timestamps, plot_save_path
    
    def assert_correlation(self, corr, expected_corr):
        """
        断言相关系数是否达到预期值
        
        Args:
            corr: 实际计算的相关系数
            expected_corr: 预期的相关系数
        
        Returns:
            (is_pass, message): 是否通过断言，以及详细的断言消息
        """
        if corr < expected_corr:
            return False, f"相关系数 {corr:.4f} 与预期 {expected_corr:.4f} 差异超过 {expected_corr - corr:.4f}"
        else:
            return True, None
        
    def assert_accuracy(self, accuracy, expected_accuracy):
        """
        断言准确度是否达到预期值
        
        Args:
            accuracy: 实际计算的准确度
            expected_accuracy: 预期的准确度
        
        Returns:
            (is_pass, message): 是否通过断言，以及详细的断言消息
        """
        if accuracy < expected_accuracy:
            return False, f"准确度 {accuracy:.4f} 与预期 {expected_accuracy:.4f} 差异超过 {expected_accuracy - accuracy:.4f}"
        else:
            return True, None
    
    def compare_accuracy(self, new_accuracy, old_accuracy):
        """
        对比新旧版本的准确度
        
        Args:
            new_accuracy: 新版本算法的准确度
            old_accuracy: 旧版本算法的准确度
        
        Returns:
            (new_accuracy, old_accuracy, improvement): 新版本准确度、旧版本准确度、提升值
        
        说明：
            提升值 = 新版本准确度 - 旧版本准确度
            提升值为正则表示新版本更好，为负则表示新版本不如旧版本
        """
        improvement = new_accuracy - old_accuracy
        print(f"新版本准确度: {new_accuracy:.4f}")
        print(f"旧版本准确度: {old_accuracy:.4f}")
        print(f"准确度提升: {improvement:.4f} ({improvement * 100:.2f}%)")
        return new_accuracy, old_accuracy, improvement
