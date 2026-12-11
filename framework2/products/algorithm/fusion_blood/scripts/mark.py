# 三个功能分支
# 提供至今为止的所有数据处理功能：
# 1. 可视化 J 峰检查结果，以确认 J 峰检测算法的效果
# 2. 可视化 I-J-K pairs 的检测效果
# 3. 如果认为上面功能的检测效果可接受，则用功能3输出features
# 程序已集成了自行设计的 J 峰稳定性特征向量，能够处理绝大多数误检和漏检情况
# 结合极端值筛除逻辑（J 峰的最大最小比例）可以达到几乎100%的检测准确性（依赖post_prase.py等做后处理）

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Button
from scipy.signal import find_peaks
import os
import glob
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Songti SC', 'STFangsong']
plt.rcParams['axes.unicode_minus'] = False

class FileManager:
    """
    文件管理器，负责处理所有文件读写操作
    """
    def __init__(self, input_folder=None, output_folder=None):
        """
        初始化文件管理器

        参数:
        input_folder: 输入文件夹路径
        output_folder: 输出文件夹路径
        """
        self.input_folder = input_folder
        self.output_folder = output_folder
        self.files = []

        if input_folder:
            self.files = sorted(glob.glob(os.path.join(input_folder, "*.txt")))

        if output_folder:
            os.makedirs(output_folder, exist_ok=True)

    def get_file_count(self):
        """获取文件总数"""
        return len(self.files)

    def get_file_path(self, index):
        """获取指定索引的文件路径"""
        if 0 <= index < len(self.files):
            return self.files[index]
        return None

    def get_filename(self, index):
        """获取指定索引的文件名"""
        filepath = self.get_file_path(index)
        if filepath:
            return os.path.basename(filepath)
        return None

    def get_base_name(self, index):
        """获取指定索引的文件基础名（不含扩展名）"""
        filename = self.get_filename(index)
        if filename:
            return os.path.splitext(filename)[0]
        return None

    def get_output_paths(self, index):
        """
        获取指定索引文件的所有输出路径

        返回:
        dict: 包含各种输出文件路径的字典
        """
        base_name = self.get_base_name(index)
        if not base_name or not self.output_folder:
            return {}

        return {
            'output_file': os.path.join(self.output_folder, f"{base_name}.txt"),
            'peaks_file': os.path.join(self.output_folder, f"{base_name}-init.txt"),
            'fp_file': os.path.join(self.output_folder, f"{base_name}-FP.txt"),
            'j_file': os.path.join(self.output_folder, f"{base_name}-J.txt"),
            'miss_file_pattern': os.path.join(self.output_folder, f"{base_name}-miss-{{start}}-{{end}}.txt")
        }

    def load_signal_data(self, index):
        """
        加载指定索引的信号数据
        """
        filepath = self.get_file_path(index)
        if not filepath:
            print(f"错误：文件索引 {index} 超出范围")
            return None, None, False

        paths = self.get_output_paths(index)
        output_file = paths.get('output_file')

        # === 内部辅助函数：兼容读取 + 自动拆分 ===
        def safe_load_and_split(path):
            try:
                # 优先尝试逗号分隔
                raw = np.loadtxt(path, dtype=float, delimiter=',')
            except ValueError:
                # 失败则尝试空格分隔
                raw = np.loadtxt(path, dtype=float)
            
            # 拆分数据
            if raw.ndim == 1:
                s1 = raw
                s2 = np.zeros_like(s1)
            else:
                s1 = raw[:, 0]
                s2 = raw[:, 1] if raw.shape[1] > 1 else np.zeros_like(raw[:, 0])
            return s1, s2

        try:
            signal1 = None
            signal2 = None
            loaded_from_processed = False

            # 1. 尝试加载已处理文件
            if output_file and os.path.exists(output_file):
                print(f"使用已处理的输出文件: {output_file}")
                signal1, signal2 = safe_load_and_split(output_file)
                loaded_from_processed = True
            else:
                # 2. 使用原始文件
                print(f"使用原始文件: {filepath}")
                signal1, signal2 = safe_load_and_split(filepath)
                loaded_from_processed = False

            # === 3. 核心修改：去基线逻辑 (np.max) ===
            # 这一步放在这里，无论数据来源是哪，都会检查并修复
            # 只要最大值超过 10000，就减去 8192
            if np.max(signal1) > 10000:
                print(f"检测到基线异常(>10000)，自动执行 -8192 处理...")
                signal1 = signal1 - 8192

            # === 4. 保存逻辑 ===
            # 如果是从原始文件读的，且有输出路径，我们把处理好的(去基线后的)数据存下来
            if not loaded_from_processed and output_file:
                # 重新组合数据用于保存
                output_data = np.column_stack([signal1, signal2])
                # fmt='%d' 存为整数，节省空间（如果数据确实是整数的话）
                # 如果你的数据有小数，建议改成 fmt='%.4f'
                np.savetxt(output_file, output_data, fmt='%d', delimiter=',') 
                print(f"已保存处理后的数据到: {output_file}")

            return signal1, signal2, True

        except Exception as e:
            print(f"加载文件失败 {filepath}: {e}")
            import traceback
            traceback.print_exc()
            return None, None, False

    def get_safe_output_path(self, original_path):
        """
        生成安全的输出文件路径，避免覆盖已存在的文件
        对于包含标签的文件名，序号会插入到标签之后

        参数:
        original_path: 原始文件路径

        返回:
        str: 安全的文件路径
        """
        if not os.path.exists(original_path):
            return original_path

        # 分离目录、文件名和扩展名
        dir_path = os.path.dirname(original_path)
        filename = os.path.basename(original_path)
        name_part, ext = os.path.splitext(filename)

        counter = 1

        # 循环查找可用的文件名
        while True:
            new_name = self._insert_counter_after_labels(name_part, counter)
            new_path = os.path.join(dir_path, f"{new_name}{ext}")

            if not os.path.exists(new_path):
                print(f"文件 {filename} 已存在，使用新文件名: {new_name}{ext}")
                return new_path
            counter += 1

            # 防止无限循环，最多尝试20次
            if counter > 20:
                print(f"警告：无法找到可用的文件名，将覆盖原文件: {original_path}")
                return original_path

    def _insert_counter_after_labels(self, name_part, counter):
        """
        在文件名的标签之后插入计数器

        例如：
        gain1-96-61-feature -> gain1-96-61_1-feature
        gain2-130-85-init -> gain2-130-85_1-init
        gain3-140-90-J -> gain3-140-90_1-J
        gain1-96-61_1-feature -> gain1-96-61_2-feature (已有序号的情况)
        """
        import re

        # 首先检查是否已经包含序号，如果有则移除旧序号
        # 匹配模式：gain数字-数字-数字_数字-后缀
        existing_counter_pattern = r'^(gain\d+-\d+-\d+)_\d+(-.*?)$'
        existing_match = re.match(existing_counter_pattern, name_part)

        if existing_match:
            # 如果已经有序号，移除旧序号，使用新序号
            prefix = existing_match.group(1)  # gain1-96-61
            suffix = existing_match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"

        # 匹配模式：gain数字-数字-数字-后缀（没有序号的情况）
        pattern = r'^(gain\d+-\d+-\d+)(-.*?)$'
        match = re.match(pattern, name_part)

        if match:
            # 如果匹配到标签格式，在标签后插入计数器
            prefix = match.group(1)  # gain1-96-61
            suffix = match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"
        else:
            # 如果不匹配标签格式，使用原来的方式
            return f"{name_part}_{counter}"

    def save_signal_data(self, index, signal1, signal2):
        """
        保存信号数据到输出文件

        参数:
        index: 文件索引
        signal1: 第一个信号
        signal2: 第二个信号

        返回:
        bool: 保存是否成功
        """
        paths = self.get_output_paths(index)
        output_file = paths.get('output_file')

        if not output_file:
            print("错误：无法确定输出文件路径")
            return False

        try:
            output_data = np.column_stack([signal1, signal2])
            np.savetxt(output_file, output_data, fmt='%d')
            return True
        except Exception as e:
            print(f"保存波形数据失败: {e}")
            return False

    def load_peaks_data(self, index):
        """
        加载峰值数据

        参数:
        index: 文件索引

        返回:
        tuple: (peaks, marked_peaks, peak_features, peak_heights, newly_added_peaks, success)
        """
        paths = self.get_output_paths(index)
        peaks_file = paths.get('peaks_file')

        if not peaks_file or not os.path.exists(peaks_file):
            print(f"峰值文件不存在: {peaks_file}")
            return [], {}, {}, {}, set(), False

        try:
            print(f"加载峰值文件: {peaks_file}")
            peaks_data = np.loadtxt(peaks_file, dtype=str)

            # 处理单行数据的情况
            if peaks_data.ndim == 1:
                peaks_data = peaks_data.reshape(1, -1)

            peaks = []
            marked_peaks = {}
            peak_features = {}
            peak_heights = {}
            newly_added_peaks = set()

            # 提取峰值索引和标记
            for row in peaks_data:
                peak_idx = int(row[0])

                # 检查文件格式，确定是否包含峰值高度
                if len(row) >= 3:  # 新格式：索引、高度、标签
                    peak_height = int(row[1])
                    is_true_peak = int(row[2])
                    feature_start_idx = 3
                else:  # 旧格式：索引、标签
                    peak_height = 0
                    is_true_peak = int(row[1])
                    feature_start_idx = 2

                # 添加到峰值列表
                if peak_idx not in peaks:
                    peaks.append(peak_idx)

                # 根据标记值设置标记状态
                if is_true_peak == 0:
                    marked_peaks[peak_idx] = False
                elif is_true_peak == 2:
                    marked_peaks[peak_idx] = 2
                    newly_added_peaks.add(peak_idx)
                else:
                    marked_peaks[peak_idx] = True

                # 记录峰值高度
                peak_heights[peak_idx] = peak_height

                # 提取特征向量
                features = ["NA", "NA", "NA", "NA", "NA", "NA"]  # 默认6个特征
                if len(row) > feature_start_idx:
                    for i in range(min(6, len(row) - feature_start_idx)):
                        if row[i + feature_start_idx] != "NA":
                            features[i] = float(row[i + feature_start_idx])

                # 保存特征向量
                peak_features[peak_idx] = features

            # 确保峰值列表有序
            peaks.sort()
            print(f"成功加载 {len(peaks)} 个峰值")
            return peaks, marked_peaks, peak_features, peak_heights, newly_added_peaks, True

        except Exception as e:
            print(f"加载峰值文件失败: {e}")
            import traceback
            traceback.print_exc()
            return [], {}, {}, {}, set(), False

    def save_peaks_data(self, index, peaks, marked_peaks, peak_features, peak_heights, target_file_type='peaks', target_file=None):
        """
        保存峰值数据到文件

        参数:
        index: 文件索引
        peaks: 峰值列表
        marked_peaks: 标记状态字典
        peak_features: 特征字典
        peak_heights: 峰值高度字典
        target_file_type: 目标文件类型 ('peaks', 'fp', 'j')
        target_file: 直接指定的文件路径（可选）

        返回:
        bool: 保存是否成功
        """
        # 如果直接指定了文件路径，使用该路径
        if target_file:
            output_file = target_file
        else:
            # 否则根据文件类型确定路径
            paths = self.get_output_paths(index)

            if target_file_type == 'peaks':
                output_file = paths.get('peaks_file')
            elif target_file_type == 'fp':
                output_file = paths.get('fp_file')
            elif target_file_type == 'j':
                output_file = paths.get('j_file')
            else:
                print(f"错误：未知的文件类型 {target_file_type}")
                return False

            if not output_file:
                print("错误：无法确定输出文件路径")
                return False

        try:
            # 创建要保存的数据
            output_data = []

            # 对峰值进行排序并去重
            sorted_peaks = sorted(list(set(peaks)))

            for peak in sorted_peaks:
                # 确定标签（1表示真，0表示假，2表示漏检找回的真）
                label = 1  # 默认为真
                if peak in marked_peaks:
                    if isinstance(marked_peaks[peak], bool):
                        label = 1 if marked_peaks[peak] else 0
                    else:
                        label = marked_peaks[peak]  # 直接使用数值标签

                # 获取峰值高度
                height = peak_heights.get(peak, 0)

                # 获取特征向量
                features = peak_features.get(peak, ["NA", "NA", "NA", "NA", "NA", "NA"])

                # 创建输出行
                row = [peak, height, label]
                for feature in features:
                    row.append(feature)

                output_data.append(row)

            # 防覆盖机制：如果文件已存在，生成新的文件名
            safe_output_file = self.get_safe_output_path(output_file)

            # 保存到文件
            with open(safe_output_file, 'w') as f:
                for row in output_data:
                    # 格式化每一行
                    formatted_row = f"{int(row[0])} {int(row[1])} {int(row[2])}"
                    for i in range(3, len(row)):
                        if row[i] == "NA":
                            formatted_row += " NA"
                        else:
                            formatted_row += f" {float(row[i]):.2f}"
                    f.write(formatted_row + "\n")

            return True

        except Exception as e:
            print(f"保存峰值文件时出错: {e}")
            import traceback
            traceback.print_exc()
            return False

    def navigate_to_next(self, current_index):
        """导航到下一个文件"""
        if current_index + 1 < len(self.files):
            return current_index + 1
        return None

    def navigate_to_prev(self, current_index):
        """导航到上一个文件"""
        if current_index > 0:
            return current_index - 1
        return None

    def is_first_file(self, current_index):
        """检查是否是第一个文件"""
        return current_index == 0

    def is_last_file(self, current_index):
        """检查是否是最后一个文件"""
        return current_index == len(self.files) - 1

class PlotManager:
    """
    图像展示管理器，负责处理所有绘图和用户界面操作
    """
    def __init__(self, signal_controller):
        """
        初始化图像展示管理器

        参数:
        signal_controller: 主控制器实例
        """
        self.controller = signal_controller

        # 图形界面相关
        self.fig = None
        self.ax1 = None
        self.ax2 = None

        # 交互状态
        self.is_selecting_range = False
        self.is_dragging = False
        self.drag_start_x = None
        self.drag_start_xlim = None
        self.click_start_x = None
        self.click_start_y = None
        self.selection_start = None
        self.selection_rect = None
        self.zoom_factor = 1.0
        self.pan_offset = 0
        self.drag_threshold = 5  # 拖拽阈值（像素）

        # 悬停效果
        self.hover_point = None
        self.hover_peak = None
        self.hover_dot = None

        # 按钮
        self.buttons = {}

    def setup_plot(self):
        """设置绘图界面"""
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(14, 10))

        # 设置子图
        self.ax1.set_title('信号1 (主信号) - 左键添加峰值，右键标记错误峰值，右键拖拽删除波形段')
        self.ax1.grid(True, alpha=0.3)

        self.ax2.set_title('信号2 (参考信号)')
        self.ax2.grid(True, alpha=0.3)

        # 添加按钮
        self._create_buttons()

        # 绑定事件
        self._bind_events()

        plt.tight_layout()

    def _create_buttons(self):
        """创建界面按钮"""
        button_configs = [
            ('prev', [0.52, 0.02, 0.1, 0.04], '上一个'),
            ('next', [0.64, 0.02, 0.1, 0.04], '下一个'),
            ('reset', [0.76, 0.02, 0.1, 0.04], '重置'),
            ('auto_check', [0.88, 0.02, 0.1, 0.04], '自动检查'),
        ]

        for name, pos, label in button_configs:
            ax_button = plt.axes(pos)
            self.buttons[name] = Button(ax_button, label)

        # 绑定按钮事件
        if hasattr(self.controller, 'next_file'):
            self.buttons['next'].on_clicked(self.controller.next_file)
        if hasattr(self.controller, 'prev_file'):
            self.buttons['prev'].on_clicked(self.controller.prev_file)
        if hasattr(self.controller, 'reset_to_init'):
            self.buttons['reset'].on_clicked(self.controller.reset_to_init)
        if hasattr(self.controller, 'auto_check_peaks'):
            self.buttons['auto_check'].on_clicked(self.controller.auto_check_peaks)

    def _bind_events(self):
        """绑定鼠标和键盘事件"""
        self.fig.canvas.mpl_connect('button_press_event', self.on_click)
        self.fig.canvas.mpl_connect('button_release_event', self.on_release)
        self.fig.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.fig.canvas.mpl_connect('scroll_event', self.on_scroll)

    def on_click(self, event):
        """处理鼠标点击事件 - 左键拖动开始"""
        if event.inaxes != self.ax1 or event.button != 1:
            return
        # 记录点击位置，用于拖拽
        self.drag_start_x = event.xdata
        self.drag_start_xlim = self.ax1.get_xlim()

    def on_release(self, event):
        """处理鼠标释放事件 - 左键拖动结束"""
        if event.inaxes != self.ax1 or event.button != 1:
            return
        # 结束拖拽并重置状态
        self.is_dragging = False
        self.drag_start_x = None
        self.drag_start_xlim = None

    def on_motion(self, event):
        """处理鼠标移动事件 - 左键拖动"""
        if (event.inaxes != self.ax1 or event.button != 1 or
            self.drag_start_x is None or event.xdata is None or
            self.drag_start_xlim is None):
            return

        if not self.is_dragging:
            self.is_dragging = True

        # 执行拖拽
        dx = self.drag_start_x - event.xdata
        new_xlim = (self.drag_start_xlim[0] + dx, self.drag_start_xlim[1] + dx)

        # 限制在数据范围内
        if self.controller.signal1 and new_xlim[0] >= 0 and new_xlim[1] <= len(self.controller.signal1):
            self.ax1.set_xlim(new_xlim)
            self.ax2.set_xlim(new_xlim)
            self.fig.canvas.draw_idle()

    def on_scroll(self, event):
        """处理滚轮缩放事件"""
        if event.inaxes not in [self.ax1, self.ax2]:
            return

        if self.controller.signal1 is None or len(self.controller.signal1) == 0:
            return

        # 获取缩放方向
        if event.step > 0:
            scale_factor = 0.9  # 向上滚动，放大
        else:
            scale_factor = 1.1  # 向下滚动，缩小

        # 获取当前鼠标位置作为缩放中心
        if event.xdata is not None:
            center_x = event.xdata
            xlim = self.ax1.get_xlim()

            # 计算新的x轴范围
            current_width = xlim[1] - xlim[0]
            new_width = current_width * scale_factor

            # 确保最小宽度
            min_width = 10
            max_width = len(self.controller.signal1)
            new_width = max(min_width, min(new_width, max_width))

            # 以鼠标位置为中心进行缩放
            left_ratio = (center_x - xlim[0]) / current_width
            new_left = center_x - new_width * left_ratio
            new_right = new_left + new_width

            # 限制在数据范围内
            if new_left < 0:
                new_left = 0
                new_right = new_width
            elif new_right > len(self.controller.signal1):
                new_right = len(self.controller.signal1)
                new_left = new_right - new_width

            # 应用新的范围
            self.ax1.set_xlim(new_left, new_right)
            self.ax2.set_xlim(new_left, new_right)
            self.fig.canvas.draw_idle()

    def update_plot(self):
        """更新绘图"""
        if self.controller.signal1 is None or len(self.controller.signal1) == 0:
            return

        # 保存当前缩放状态
        current_xlim = self.ax1.get_xlim() if self.ax1 else (0, len(self.controller.signal1))

        # 清除之前的绘图
        self.ax1.clear()
        self.ax2.clear()

        # 绘制信号
        x = np.arange(len(self.controller.signal1))
        self.ax1.plot(x, self.controller.signal1, 'b-', linewidth=1, label='信号1')
        if self.controller.signal2 is not None:
            self.ax2.plot(x, self.controller.signal2, 'g-', linewidth=1, label='信号2')

        # 删除范围功能已移除

        # 绘制峰值点
        self._draw_peaks()

        # 设置标题和标签
        filename = self.controller.current_filename
        peak_count = len(set(self.controller.current_peaks))
        self.ax1.set_title(f'{filename} - 信号1 (峰值数: {peak_count})')
        self.ax1.set_ylabel('幅值')
        self.ax1.grid(True, alpha=0.3)
        self.ax1.legend()

        self.ax2.set_title('信号2 (参考信号)')
        self.ax2.set_xlabel('样本点')
        self.ax2.set_ylabel('幅值')
        self.ax2.grid(True, alpha=0.3)

        # 保持x轴对齐
        xlim = self.ax1.get_xlim()
        self.ax2.set_xlim(xlim)

        # 恢复之前的缩放状态
        if hasattr(self, 'zoom_factor') and self.zoom_factor != 1.0:
            self.ax1.set_xlim(current_xlim)
            self.ax2.set_xlim(current_xlim)

        self.fig.canvas.draw()

    def _draw_peaks(self):
        """绘制峰值点"""
        true_peaks = []
        false_peaks = []
        user_added_peaks = []

        # 确保没有重复的峰值
        unique_peaks = list(set(self.controller.current_peaks))

        for peak in unique_peaks:
            if peak < len(self.controller.signal1):
                if peak in self.controller.marked_peaks:
                    if self.controller.marked_peaks[peak] == 2:  # 漏检找回的真
                        user_added_peaks.append(peak)
                    elif not self.controller.marked_peaks[peak]:  # 错误峰值
                        false_peaks.append(peak)
                    else:  # 正确峰值
                        true_peaks.append(peak)
                else:
                    true_peaks.append(peak)  # 默认为正确峰值

        # 绘制正确的峰值点（红色）
        if true_peaks:
            true_peak_y = [self.controller.signal1[p] for p in true_peaks]
            self.ax1.scatter(true_peaks, true_peak_y, color='red', s=50, zorder=5, label='正确峰值')

        # 绘制漏检找回的峰值点（绿色星形）
        if user_added_peaks:
            user_peak_y = [self.controller.signal1[p] for p in user_added_peaks]
            self.ax1.scatter(user_added_peaks, user_peak_y, color='lime', s=80, zorder=6, marker='*', label='漏检找回的峰值')

        # 绘制错误的峰值点（灰色×）
        if false_peaks:
            false_peak_y = [self.controller.signal1[p] for p in false_peaks]
            self.ax1.scatter(false_peaks, false_peak_y, color='gray', s=50, zorder=4, label='错误峰值', marker='x')

    def show(self):
        """显示图形界面"""
        plt.show()

class PeakDetector:
    def __init__(self, signal=None, sampling_rate=64):
        self.signal = signal
        self.sampling_rate = sampling_rate
        self.peaks = None  # 存储最终检测到的峰

    def detect_peaks_complete(self, y_values, sampling_rate=64, min_distance=15, adaptive=True):
        """
        完整的波峰检测流程，包含所有优化步骤，与visualize_features.py的extract_features功能一致

        参数:
        y_values: 波形数据的Y值
        sampling_rate: 采样率(Hz)，默认64Hz
        min_distance: 波峰之间的最小距离，默认25个采样点
        adaptive: 是否使用自适应窗口方法，默认True

        返回:
        peaks: 经过完整处理流程的波峰索引数组
        """
        # 检测波峰
        peaks = self.detect_peaks(y_values, sampling_rate=sampling_rate, min_distance=min_distance, adaptive=adaptive)

        if len(peaks) < 15:
            print("自适应方法未检测到足够波峰，尝试改进方法 ")
            peaks = self.detect_peaks(y_values, sampling_rate=sampling_rate, min_distance=min_distance, adaptive=adaptive)
            print(f"改进方法检测到 {len(peaks)} 个波峰")

            if len(peaks) < 15:
                print("改进方法未检测到足够波峰，使用基础方法")
                peaks, _ = find_peaks(y_values, height=np.mean(y_values), distance=40, prominence=0.5)
                print(f"基础方法检测到 {len(peaks)} 个波峰")

        # 优化J点检测
        peaks = self.refine_j_points(peaks, y_values, sampling_rate)
        print(f"J点优化后检测到 {len(peaks)} 个J点")

        # 检测并修复漏检的J峰
        peaks = self.detect_missed_j_peaks(peaks, y_values, sampling_rate)
        print(f"漏检修复后检测到 {len(peaks)} 个J点")

        # 根据信号时长验证和优化J峰检测
        peaks = self.validate_and_optimize_j_peaks(peaks, y_values, sampling_rate)

        # 使用局部最高点策略修正J峰位置
        peaks = self.refine_j_peaks_by_local_maxima(peaks, y_values, sampling_rate)
        print(f"局部最高点修正后检测到 {len(peaks)} 个J点")

        # 全局分析J-J间隔，找出并修复异常区域内的漏检J峰
        peaks = self.analyze_and_fix_global_jj_intervals(peaks, y_values, sampling_rate)
        print(f"全局间隔分析后检测到 {len(peaks)} 个J点")

        return peaks

    def detect_peaks(self, y_values, sampling_rate=64, min_distance=15, adaptive=True):
        """
        波峰(J峰)检测算法，自动选择合适的检测方法

        参数:
        y_values: 波形数据的Y值
        sampling_rate: 采样率(Hz)，默认64Hz
        min_distance: 波峰之间的最小距离，默认25个采样点 [可调参数] - 对应最高心率约150bpm
        adaptive: 是否使用自适应窗口方法，默认True

        返回:
        peaks: 检测到的波峰索引数组
        """
        # 计算信号的基本统计特征
        signal_mean = np.mean(y_values)
        signal_std = np.std(y_values)
        
        # 方法1: 自适应窗口检测
        if adaptive:
            data_length = len(y_values)
            peaks = []
            window_size = 150  # [可调参数] - 窗口大小，约2.3秒数据
            
            # 使用滑动窗口分析信号
            for i in range(0, data_length - window_size, window_size // 2):
                window = y_values[i:i + window_size]
                
                # 计算窗口内的统计特征
                window_mean = np.mean(window)
                window_std = np.std(window)
                
                # 在窗口内检测波峰
                window_peaks, _ = find_peaks(
                    window,
                        height=window_mean + 0.5 * window_std,  # [可调参数] - 高度阈值，增大会减少检测到的峰
                    distance=min_distance,
                        prominence=0.5  # [可调参数] - 突出度，增大会要求峰更明显
                )
                
                # 将窗口内的波峰索引转换为全局索引
                for peak in window_peaks:
                    global_peak = i + peak
                    peaks.append(global_peak)
            
            # 合并重叠窗口检测到的重复波峰
            peaks = np.array(peaks)
            if len(peaks) > 0:
                # 按索引排序
                peaks = np.sort(peaks)
                # 移除距离太近的波峰
                mask = np.ones(len(peaks), dtype=bool)
                for i in range(1, len(peaks)):
                    if peaks[i] - peaks[i-1] < min_distance:
                        mask[i] = False
                peaks = peaks[mask]
        
        # 方法2: 全局阈值检测
        if not adaptive or len(peaks) < 5:
            # 使用find_peaks进行初步检测
            peaks, _ = find_peaks(
                y_values,
                height=signal_mean + 0.5 * signal_std,  # [可调参数] - 高度阈值，值越大检测到的峰越少
                distance=min_distance,
                prominence=0.5  # [可调参数] - 突出度要求，值越大要求峰更显著
            )
            
            # 如果没有检测到足够的波峰，降低阈值重试
            if len(peaks) < 5:
                peaks, _ = find_peaks(
                    y_values,
                    height=signal_mean,  # 降低高度阈值
                    distance=min_distance,
                    prominence=0.3  # 降低突出度阈值
                )
        
        # 如果两种方法都不成功，使用更宽松的参数
        if len(peaks) < 3:
            peaks, _ = find_peaks(
                y_values,
                height=signal_mean * 0.8,  # 进一步降低高度阈值
                distance=min_distance // 2,  # 允许更近的峰
                prominence=0.2  # 降低突出度要求
            )
        
        return peaks

    def find_true_peak(self, y_values, approx_peak, window=5):
        """
        在近似波峰位置附近寻找真实的波峰位置
        
        参数:
        y_values: 波形数据的Y值
        approx_peak: 近似波峰位置
        window: 搜索窗口大小
        
        返回:
        true_peak: 真实的波峰位置
        """
        start = max(0, approx_peak - window)
        end = min(len(y_values), approx_peak + window + 1)
        
        window_data = y_values[start:end]
        true_peak = start + np.argmax(window_data)
        
        return true_peak

    def check_adjacent_j_height_continuity(self, peaks, y_values, threshold=0.3):
        """
        检查相邻J峰高度的连续性，识别高度差交替变化的模式(高-低-高-低)
        
        参数:
        peaks: J峰索引数组
        y_values: 波形数据
        threshold: 相对高度差阈值，超过此值被认为不连续 [可调参数] - 增大此值会降低检测灵敏度
        
        返回:
        is_continuous: 高度是否连续
        alternating_pattern: 是否存在高-低-高-低的交替模式
        high_peaks: 如果存在交替模式，返回可能的真实J峰（较高的那组）
        """
        if len(peaks) < 4:  # 至少需要4个峰才能识别交替模式
            return True, False, peaks
        
        # 提取J峰高度
        heights = y_values[peaks]
        mean_height = np.mean(heights)
        
        # 计算相邻高度差
        height_diffs = np.diff(heights)
        relative_diffs = height_diffs / mean_height  # 相对于平均高度的差异
        
        # 检查高度差是否存在交替正负模式
        signs = np.sign(height_diffs)
        sign_changes = np.abs(np.diff(signs))
        
        # 计算交替比例和大高度差比例
        alternating_ratio = np.sum(sign_changes == 2) / len(sign_changes)  # [可调参数] - 符号变化为2表示从正变负或从负变正
        rel_diff_magnitudes = np.abs(relative_diffs)
        large_diffs = rel_diff_magnitudes > threshold
        large_diff_ratio = np.sum(large_diffs) / len(rel_diff_magnitudes)
        
        # 判断条件
        alternating_threshold = 0.3  # 越大，符号交替规律越严格
        large_diff_threshold = 0.5  # 越大，高度差需要越显著
        
        is_continuous = not (large_diff_ratio > large_diff_threshold and alternating_ratio > alternating_threshold)
        alternating_pattern = alternating_ratio > alternating_threshold and large_diff_ratio > large_diff_threshold
        
        # 如果检测到交替模式，确定哪组峰是真实的
        if alternating_pattern:
            # 直接计算并返回高峰组，不依赖心率判断
            high_group = heights > mean_height
            _ = ~high_group  # low_group保留用于未来扩展
            
            # 策略2: 奇偶分组（如果严格交替）
            even_indices = np.arange(0, len(peaks), 2)
            odd_indices = np.arange(1, len(peaks), 2)
            
            even_mean = np.mean(heights[even_indices])
            odd_mean = np.mean(heights[odd_indices])
            
            # 如果奇偶分组的均值差异明显，使用奇偶分组
            odd_even_threshold = threshold * mean_height  # [可调参数] - 奇偶组均值差异阈值
            
            if abs(even_mean - odd_mean) > odd_even_threshold:
                if even_mean > odd_mean:
                    high_peaks = peaks[even_indices]
                else:
                    high_peaks = peaks[odd_indices]
            else:
                # 否则使用高度阈值分组
                high_peaks = peaks[high_group]
            return False, True, high_peaks
        
        return is_continuous, False, peaks

    def refine_j_points(self, peaks, y_values, sampling_rate=64):
        """
        优化J点检测，解决J峰double问题和其他检测问题
        
        参数:
        peaks: 初步检测到的波峰索引
        y_values: 波形数据
        sampling_rate: 采样率(Hz)，默认64Hz
        
        返回:
        refined_peaks: 优化后的波峰索引
        """
        if len(peaks) < 3:
            return peaks
        
        # 对波峰按时间顺序排序
        peaks = np.sort(peaks)
        
        # 步骤1: 过滤过近的波峰（根据生理间隔限制）
        # 最小J-J间隔：假设最大心率为180bpm，对应的最小间隔为60/180*sampling_rate
        min_jj_interval = int(60 / 180 * sampling_rate)  # [可调参数] - 调整此值会影响最大允许心率
        
        # 标记需要保留的峰
        keep_mask = np.ones(len(peaks), dtype=bool)
        for i in range(1, len(peaks)):
            if peaks[i] - peaks[i-1] < min_jj_interval:
                # 如果间隔过小，保留高度较高的峰
                if y_values[peaks[i]] > y_values[peaks[i-1]]:
                    keep_mask[i-1] = False
                else:
                    keep_mask[i] = False
        
        # 应用过滤
        peaks = peaks[keep_mask]
        
        # 步骤2: 检查相邻J峰高度的连续性，识别高-低-高-低交替模式
        if len(peaks) >= 4:
            _, alternating_pattern, high_peaks = self.check_adjacent_j_height_continuity(peaks, y_values)
            
            if alternating_pattern:
                # 不再验证心率，直接采用高峰组结果
                peaks = high_peaks
        
        # 步骤3: 基于高度分布分析，解决可能的double峰问题
        if len(peaks) > 5:  # 需要足够多的峰点才能进行分析
            j_heights = y_values[peaks]
            mean_height = np.mean(j_heights)
            std_height = np.std(j_heights)
            
            # 检查高度分布，判断是否存在明显的双峰分布
            high_peaks = j_heights > mean_height
            low_peaks = j_heights <= mean_height
            high_count = np.sum(high_peaks)
            low_count = np.sum(low_peaks)
            
            # 计算高峰组和低峰组的平均高度差异
            if high_count > 0 and low_count > 0:
                high_mean = np.mean(j_heights[high_peaks])
                low_mean = np.mean(j_heights[low_peaks])
                abs_height_diff = high_mean - low_mean
                rel_height_diff = abs_height_diff / mean_height  # 相对高度差
                height_diff_ratio = abs_height_diff / std_height
                
                # 当相对高度差异超过阈值时，判断可能存在double峰问题
                rel_height_threshold = 0.2  # [可调参数] - 相对高度差异阈值
                height_diff_threshold = 1.5  # [可调参数] - 高度差异与标准差的比值阈值
                
                if rel_height_diff > rel_height_threshold or height_diff_ratio > height_diff_threshold:
                    # 计算J-J间隔，并与期望的心率范围比较
                    jj_intervals = np.diff(peaks) / sampling_rate
                    mean_interval = np.mean(jj_intervals)
                    current_hr = 60 / mean_interval
                    
                    # 如果心率过高，可能存在double峰问题
                    if current_hr > 150:  # [可调参数] - 高心率阈值
                        
                        # 使用只保留高峰群的结果，重新计算心率
                        high_peaks_indices = peaks[j_heights > mean_height]
                        
                        if len(high_peaks_indices) > 1:
                            high_hr = 60 / np.mean(np.diff(high_peaks_indices) / sampling_rate)
                            
                            # 如果保留高峰后的心率更合理，采用高峰群
                            if 60 <= high_hr <= 150:  # [可调参数] - 心率合理性范围
                                peaks = high_peaks_indices
    
        # 步骤4: 最终校验 - 确保心率合理性和J峰一致性
        if len(peaks) > 5:
            # 计算J-J间隔和对应的心率
            jj_intervals = np.diff(peaks)
            median_interval = np.median(jj_intervals)
            heart_rate = 60 / median_interval
            
            # 如果心率极高，可能仍然存在检测问题
            if heart_rate > 150:  # [可调参数] - 高心率阈值
                # 计算波峰高度的变异系数
                peak_heights = y_values[peaks]
                height_mean = np.mean(peak_heights)
                height_std = np.std(peak_heights)
                height_cv = height_std / height_mean
                
                # 如果变异系数较大，尝试再次过滤
                if height_cv > 0.25 and len(peaks) >= 10:  # [可调参数] - 变异系数阈值
                    # 使用更严格的阈值过滤低峰
                    strict_threshold = height_mean + 0.5 * height_std  # [可调参数] - 严格高度阈值
                    high_peaks_mask = peak_heights > strict_threshold
                    
                    if np.sum(high_peaks_mask) >= 5:
                        high_peaks_indices = peaks[high_peaks_mask]
                        # 重新计算心率
                        if len(high_peaks_indices) > 1:
                            high_hr = 60 / np.mean(np.diff(high_peaks_indices) / sampling_rate)
                            
                            if 60 <= high_hr <= 150:  # [可调参数] - 心率合理性范围
                                peaks = high_peaks_indices
        
        return peaks

    def validate_and_optimize_j_peaks(self, peaks, y_values, sampling_rate=64):
        """
        根据信号时长验证J峰数量的合理性，并在必要时优化检测
        
        参数:
        y_values: 波形数据
        peaks: 初步检测到的J峰索引数组
        sampling_rate: 采样率(Hz)，默认64Hz
        
        返回:
        peaks: 优化后的J峰索引数组
        """
        # 计算信号时长（秒）
        signal_duration = len(y_values) / sampling_rate
        
        # 计算当前检测到的心率
        if len(peaks) > 1:
            current_hr = 60 * len(peaks) / signal_duration
        else:
            current_hr = 0
        
        # 基于生理学参数的验证
        min_heart_rate = 60  # [可调参数] - 预期最低心率，典型健康人值为60bpm
        min_expected_peaks = int(np.ceil(signal_duration * min_heart_rate / 60))
        
        # 如果检测到的J峰数量明显偏少
        if len(peaks) < min_expected_peaks:
            # 策略1：降低检测阈值，使用更敏感的参数
            height_threshold = np.mean(y_values) * 0.8  # [可调参数] - 降低高度阈值以捕获更多峰
            min_peak_distance = int(sampling_rate * 0.4)  # [可调参数] - 最小峰距，对应最高心率约150bpm
            prominence_threshold = 0.3  # [可调参数] - 降低突出度要求
            
            peaks_sensitive, _ = find_peaks(
                y_values,
                height=height_threshold,
                distance=min_peak_distance,
                prominence=prominence_threshold
            )
            
            if len(peaks_sensitive) > len(peaks):
                # 对新检测到的峰进行高度分析
                peak_heights = y_values[peaks_sensitive]
                height_mean = np.mean(peak_heights)
                height_std = np.std(peak_heights)
                
                # 使用较宽松的高度阈值
                height_filter_threshold = height_mean - 0.5 * height_std  # [可调参数] - 宽松的高度过滤阈值
                valid_peaks = peaks_sensitive[peak_heights > height_filter_threshold]
                
                if len(valid_peaks) > len(peaks):
                    peaks = valid_peaks
            
            # 策略2：如果仍然不够，尝试使用局部自适应阈值
            if len(peaks) < min_expected_peaks:
                # 将信号分成多个窗口进行分析
                window_size = int(sampling_rate * 2)  # [可调参数] - 2秒窗口
                step_size = int(window_size * 0.5)  # [可调参数] - 50%重叠
                
                all_local_peaks = []
                
                for start in range(0, len(y_values) - window_size, step_size):
                    window = y_values[start:start + window_size]
                    window_mean = np.mean(window)
                    
                    # 在窗口内使用更低的阈值检测峰值
                    local_peaks, _ = find_peaks(
                        window,
                        height=window_mean * 0.7,  # [可调参数] - 窗口内高度阈值
                        distance=min_peak_distance,
                        prominence=0.2  # [可调参数] - 窗口内突出度阈值
                    )
                    
                    # 转换为全局索引
                    global_peaks = local_peaks + start
                    all_local_peaks.extend(global_peaks)
                
                # 去除重复的峰值
                unique_peaks = np.unique(all_local_peaks)
                
                if len(unique_peaks) > len(peaks):
                    # 验证这些峰的合理性
                    if len(unique_peaks) > 1:
                        intervals = np.diff(unique_peaks)
                        
                        # 过滤不合理的间隔
                        min_interval = sampling_rate * 0.4  # [可调参数] - 最小有效间隔，对应最高心率约150bpm
                        max_interval = sampling_rate * 1.0  # [可调参数] - 最大有效间隔，对应最低心率约60bpm
                        
                        valid_intervals = (intervals >= min_interval) & (intervals <= max_interval)
                        
                        if np.any(valid_intervals):
                            valid_indices = np.ones(len(unique_peaks), dtype=bool)
                            valid_indices[1:] = valid_intervals
                            validated_peaks = unique_peaks[valid_indices]
                            
                            if len(validated_peaks) > len(peaks):
                                peaks = validated_peaks
        
        # 最终验证：检查间隔的合理性
        if len(peaks) > 1:
            intervals = np.diff(peaks) / sampling_rate
            
            # 设置合理的J-J间隔范围
            min_valid_interval = 0.4  # [可调参数] - 最小有效间隔，对应最高心率约150bpm
            max_valid_interval = 1.0  # [可调参数] - 最大有效间隔，对应最低心率约60bpm
            
            valid_intervals = (intervals >= min_valid_interval) & (intervals <= max_valid_interval)
            
            if not np.all(valid_intervals):
                invalid_count = np.sum(~valid_intervals)
                
                # 移除不合理间隔相关的峰值
                valid_peaks = []
                valid_peaks.append(peaks[0])  # 保留第一个峰
                
                for i in range(len(intervals)):
                    if valid_intervals[i]:
                        valid_peaks.append(peaks[i + 1])
                
                peaks = np.array(valid_peaks)
        
        # 输出最终结果
        final_hr = 60 * len(peaks) / signal_duration if len(peaks) > 0 else 0
        return peaks

    def refine_j_peaks_by_local_maxima(self, peaks, y_values, sampling_rate=64):
        """
        根据局部最高点优化J峰位置
        策略：假设三个连续J峰中，如果两端J峰可信，则中间J峰应该是两端之间的最高点
        
        参数:
        peaks: J峰索引数组
        y_values: 波形数据
        sampling_rate: 采样率(Hz)，默认64Hz
        
        返回:
        refined_peaks: 优化后的J峰索引数组
        """
        if len(peaks) < 3:  # 至少需要3个峰才能应用此策略
            return peaks
        
        # 复制原始峰值列表
        refined_peaks = peaks.copy()
        
        # 计算J-J间隔
        jj_intervals = np.diff(peaks)
        median_interval = np.median(jj_intervals)
        
        # 设置合理的J-J间隔偏差阈值
        deviation_threshold = 0.20  # [可调参数] - 间隔偏差阈值，增大此值会减少需要修正的J峰数量
        
        # 用于标记需要检查的J峰（可能不准确的J峰）
        check_peaks = []
        
        # 找出可能不准确的J峰（通过分析间隔变化）
        for i in range(1, len(peaks) - 1):
            prev_interval = peaks[i] - peaks[i-1]
            next_interval = peaks[i+1] - peaks[i]
            
            # 计算前后间隔比例，判断是否不均匀
            interval_ratio = prev_interval / next_interval if next_interval > 0 else float('inf')
            
            # 如果前后间隔差异较大，标记为可能不准确
            if (interval_ratio < 1 - deviation_threshold or interval_ratio > 1 + deviation_threshold):
                check_peaks.append(i)
        
        # 如果没有需要检查的峰，直接返回
        if not check_peaks:
            return refined_peaks
        
        # 对每个可能不准确的J峰进行修正
        for idx in check_peaks:
            # 获取相邻的两个J峰位置
            prev_j = peaks[idx-1]
            current_j = peaks[idx]
            next_j = peaks[idx+1]
            
            # 假设前后两个J峰是准确的，在它们之间寻找最高点
            # 设置搜索边界，避免包含已知的J峰
            buffer = int(sampling_rate * 0.1)  # [可调参数] - 安全边界
            search_start = prev_j + buffer
            search_end = next_j - buffer
            
            if search_end <= search_start:  # 搜索范围无效
                continue
            
            # 在搜索范围内寻找最高点
            max_idx = search_start + np.argmax(y_values[search_start:search_end+1])
            
            # 判断找到的最高点是否合理（应当不低于当前J峰高度）
            height_threshold = 0.85  # [可调参数] - 高度比较阈值，允许略微低于当前J峰
            
            if y_values[max_idx] > y_values[current_j] * height_threshold:
                refined_peaks[idx] = max_idx
        
        # 返回修正后的峰值列表
        return np.array(refined_peaks)

    def analyze_and_fix_global_jj_intervals(self, peaks, y_values, sampling_rate=64):
        """
        全局分析J-J间隔，发现异常大的间隔并在这些区域内寻找漏检的J峰
        
        参数:
        peaks: 检测到的J峰索引数组
        y_values: 原始信号数据
        sampling_rate: 采样率(Hz)，默认64Hz
        
        返回:
        peaks: 补充漏检J峰后的索引数组
        """
        if len(peaks) < 5:  # 需要足够多的J峰来进行统计分析
            return peaks
        
        # 计算J-J间隔
        jj_intervals = np.diff(peaks)
        median_interval = np.median(jj_intervals)
        mean_interval = np.mean(jj_intervals)
        std_interval = np.std(jj_intervals)
        
        # 计算心率相关信息（用于验证）
        median_hr = 60 * sampling_rate / median_interval
        
        # 设置异常间隔的阈值
        # 使用中位数而非均值，因为中位数对异常值不敏感
        anomaly_threshold = 1.5  # [可调参数] - 异常间隔阈值倍数
        anomaly_threshold_value = median_interval * anomaly_threshold
        
        # 找出异常大的J-J间隔
        anomaly_intervals = []
        for i in range(len(jj_intervals)):
            if jj_intervals[i] > anomaly_threshold_value:
                start_idx = peaks[i]
                end_idx = peaks[i+1]
                interval_size = jj_intervals[i]
                anomaly_intervals.append((i, start_idx, end_idx, interval_size))
        
        if not anomaly_intervals:
            return peaks
        
        # 在异常区域内寻找漏检的J峰
        new_peaks = []
        for i, start_idx, end_idx, interval_size in anomaly_intervals:
            # 创建搜索范围
            search_margin = int(median_interval * 0.1)  # [可调参数] - 搜索边界
            search_start = start_idx + search_margin
            search_end = end_idx - search_margin
            
            if search_end <= search_start:
                continue
            
            # 在该区域内使用更敏感的参数寻找局部峰值
            search_region = y_values[search_start:search_end]
            if len(search_region) < 3:
                continue
            
            # 计算区域内的统计特性
            region_mean = np.mean(search_region)
            region_std = np.std(search_region)
            
            # 估计在该间隔内漏检的J峰数量
            expected_peaks = round(interval_size / median_interval) - 1
            expected_interval = interval_size / (expected_peaks + 1)
            
            # 使用三种方法尝试寻找漏检的J峰
            # 方法1: 基于预期位置直接搜索
            potential_peaks_method1 = []
            for j in range(1, expected_peaks + 1):
                expected_pos = int(start_idx + j * expected_interval)
                if expected_pos <= search_start or expected_pos >= search_end:
                    continue
                
                # 在预期位置附近搜索局部最大值
                window_size = int(median_interval * 0.2)  # [可调参数] - 局部搜索窗口
                window_start = max(search_start, expected_pos - window_size)
                window_end = min(search_end, expected_pos + window_size)
                
                if window_end <= window_start or window_end >= len(y_values):
                    continue
                
                # 寻找局部最高点
                local_region = y_values[window_start:window_end]
                if len(local_region) < 3:
                    continue
                
                try:
                    local_peaks, _ = find_peaks(local_region, height=region_mean)
                    
                    if len(local_peaks) > 0:
                        # 获取窗口内最高的峰
                        peak_heights = local_region[local_peaks]
                        best_peak_idx = local_peaks[np.argmax(peak_heights)]
                        global_peak_idx = window_start + best_peak_idx
                        
                        # 只有当峰值高度足够高时才考虑
                        min_height_threshold = region_mean + 0.3 * region_std  # [可调参数] - 最小高度阈值
                        
                        if y_values[global_peak_idx] > min_height_threshold:
                            potential_peaks_method1.append(global_peak_idx)
                except Exception as e:
                    pass
                
            # 方法2: 在整个区域内使用find_peaks寻找所有可能的峰
            potential_peaks_method2 = []
            try:
                # 降低阈值以捕获更多可能的峰
                local_peaks, _ = find_peaks(
                    search_region,
                    height=region_mean * 0.85,  # [可调参数] - 高度阈值
                    prominence=0.3  # [可调参数] - 峰的显著性
                )
                
                if len(local_peaks) > 0:
                    for peak_idx in local_peaks:
                        global_peak_idx = search_start + peak_idx
                        potential_peaks_method2.append(global_peak_idx)
            except Exception as e:
                pass
                
            # 方法3: 使用固定步长在间隔内搜索局部极大值
            potential_peaks_method3 = []
            try:
                step_size = int(median_interval * 0.1)  # [可调参数] - 步长
                if step_size < 3:
                    step_size = 3
                
                for pos in range(search_start + step_size, search_end - step_size, step_size):
                    # 检查是否为局部极大值
                    if y_values[pos] > y_values[pos-1] and y_values[pos] > y_values[pos+1]:
                        if y_values[pos] > region_mean:
                            potential_peaks_method3.append(pos)
            except Exception as e:
                pass
                
            # 合并所有方法找到的峰，并去重
            all_potential_peaks = np.unique(potential_peaks_method1 + potential_peaks_method2 + potential_peaks_method3)
            
            # 如果找到的峰太多，根据高度选择最可能的几个
            if len(all_potential_peaks) > expected_peaks * 2:
                # 按高度排序
                heights = y_values[all_potential_peaks]
                sorted_indices = np.argsort(-heights)  # 降序排序
                all_potential_peaks = all_potential_peaks[sorted_indices[:expected_peaks]]
            
            if len(all_potential_peaks) > 0:
                # 按位置排序
                all_potential_peaks = np.sort(all_potential_peaks)
                
                # 验证这些峰之间的间隔是否合理
                if len(all_potential_peaks) > 1:
                    internal_intervals = np.diff(all_potential_peaks)
                    min_allowed = median_interval * 0.6  # [可调参数] - 最小允许间隔
                    valid_intervals = internal_intervals >= min_allowed
                    
                    if not np.all(valid_intervals):
                        # 保留第一个峰
                        filtered_peaks = [all_potential_peaks[0]]
                        
                        for j in range(1, len(all_potential_peaks)):
                            if all_potential_peaks[j] - filtered_peaks[-1] >= min_allowed:
                                filtered_peaks.append(all_potential_peaks[j])
                        
                        all_potential_peaks = np.array(filtered_peaks)
                
                # 验证这些峰是否与现有J峰有合理间隔
                valid_peaks = []
                for peak in all_potential_peaks:
                    # 计算与最近现有J峰的间隔
                    distances = np.abs(peaks - peak)
                    min_distance = np.min(distances)
                    
                    if min_distance >= median_interval * 0.65:  # [可调参数] - 最小允许与现有J峰的间隔
                        valid_peaks.append(peak)
                
                if valid_peaks:
                    new_peaks.extend(valid_peaks)
        
        # 如果发现新的J峰，合并到现有峰中
        if new_peaks:
            peaks = np.sort(np.append(peaks, new_peaks))
        
        return peaks

    def detect_missed_j_peaks(self, peaks, y_values, sampling_rate=64):
        """
        检测并修复漏检的J峰，并对新添加的J峰周围区域再次检查
        
        参数:
        peaks: 初步检测到的J峰索引数组
        y_values: 波形数据
        sampling_rate: 采样率(Hz)，默认64Hz
        
        返回:
        peaks: 补充漏检J峰后的索引数组
        """
        if len(peaks) < 3:
            return peaks
        
        # 使用原始峰值的副本进行操作
        current_peaks = np.array(peaks)
        total_added_peaks = []
        iteration_count = 0
        max_iterations = 3  # 最大迭代次数
        search_window = 300  # 搜索窗口大小
        regions_to_check = []  # 需要检查的区域
        
        while iteration_count < max_iterations:
            iteration_count += 1
            newly_added_peaks = []
            
            # 计算所有J-J间隔
            jj_intervals = np.diff(current_peaks)
            median_interval = np.median(jj_intervals)
            max_deviation = 0.20
            max_allowed_interval = median_interval * (1 + max_deviation)
            
            # 第一次迭代检查所有间隔，后续迭代只检查指定区域
            if iteration_count == 1 or not regions_to_check:
                # 检查所有J-J间隔
                for i in range(len(current_peaks) - 1):
                    current_interval = current_peaks[i+1] - current_peaks[i]
                    
                    if current_interval > max_allowed_interval:
                        # 计算可能漏检的J峰数量
                        missed_count = round(current_interval / median_interval) - 1
                        
                        if missed_count >= 1:
                            # 创建搜索范围
                            start_idx = current_peaks[i]
                            end_idx = current_peaks[i+1]
                            search_margin = int(median_interval * 0.1)  # 搜索边界
                            search_start = start_idx + search_margin
                            search_end = end_idx - search_margin
                            
                            if search_end <= search_start:
                                continue
                            
                            # 在该区域内寻找局部峰值
                            search_region = y_values[search_start:search_end]
                            if len(search_region) < 3:
                                continue
                            
                            # 计算区域内的统计特性
                            region_mean = np.mean(search_region)
                            region_std = np.std(search_region)
                            
                            # 估计在该间隔内漏检的J峰的位置
                            expected_peaks = []
                            for j in range(1, missed_count + 1):
                                expected_pos = int(start_idx + j * (current_interval / (missed_count + 1)))
                                if expected_pos > search_start and expected_pos < search_end:
                                    expected_peaks.append(expected_pos)
                            
                            # 在每个预期位置附近搜索实际峰值
                            for expected_pos in expected_peaks:
                                # 在预期位置附近搜索局部最大值
                                window_size = int(median_interval * 0.2)  # 局部搜索窗口
                                window_start = max(search_start, expected_pos - window_size)
                                window_end = min(search_end, expected_pos + window_size)
                                
                                if window_end <= window_start or window_end >= len(y_values):
                                    continue
                                
                                # 寻找局部最高点
                                local_region = y_values[window_start:window_end]
                                if len(local_region) < 3:
                                    continue
                                
                                try:
                                    local_peaks, _ = find_peaks(local_region, height=region_mean)
                                    
                                    if len(local_peaks) > 0:
                                        # 获取窗口内最高的峰
                                        peak_heights = local_region[local_peaks]
                                        best_peak_idx = local_peaks[np.argmax(peak_heights)]
                                        global_peak_idx = window_start + best_peak_idx
                                        
                                        # 只有当峰值高度足够高时才考虑
                                        min_height_threshold = region_mean + 0.3 * region_std
                                        
                                        if y_values[global_peak_idx] > min_height_threshold:
                                            # 确保与现有峰值有足够的距离
                                            distances = np.abs(current_peaks - global_peak_idx)
                                            min_distance = np.min(distances)
                                            
                                            if min_distance >= median_interval * 0.65:
                                                newly_added_peaks.append(global_peak_idx)
                                except Exception as e:
                                    pass
            else:
                # 只检查指定的区域
                for region_start, region_end, region_peaks in regions_to_check:
                    if len(region_peaks) < 2:
                        continue
                        
                    # 计算区域内J-J间隔
                    region_intervals = np.diff(region_peaks)
                    for i in range(len(region_intervals)):
                        if region_intervals[i] > max_allowed_interval:
                            start_peak = region_peaks[i]
                            end_peak = region_peaks[i+1]
                            interval = region_intervals[i]
                            
                            # 计算可能漏检的J峰数量
                            missed_count = round(interval / median_interval) - 1
                            
                            if missed_count >= 1:
                                # 创建搜索范围
                                search_margin = int(median_interval * 0.1)
                                search_start = start_peak + search_margin
                                search_end = end_peak - search_margin
                                
                                if search_end <= search_start:
                                    continue
                                
                                # 在该区域内寻找局部峰值
                                search_region = y_values[search_start:search_end]
                                if len(search_region) < 3:
                                    continue
                                
                                # 计算区域内的统计特性
                                region_mean = np.mean(search_region)
                                region_std = np.std(search_region)
                                
                                # 估计在该间隔内漏检的J峰的位置
                                expected_peaks = []
                                for j in range(1, missed_count + 1):
                                    expected_pos = int(start_peak + j * (interval / (missed_count + 1)))
                                    if expected_pos > search_start and expected_pos < search_end:
                                        expected_peaks.append(expected_pos)
                                
                                # 在每个预期位置附近搜索实际峰值
                                for expected_pos in expected_peaks:
                                    window_size = int(median_interval * 0.2)
                                    window_start = max(search_start, expected_pos - window_size)
                                    window_end = min(search_end, expected_pos + window_size)
                                    
                                    if window_end <= window_start or window_end >= len(y_values):
                                        continue
                                    
                                    local_region = y_values[window_start:window_end]
                                    if len(local_region) < 3:
                                        continue
                                    
                                    try:
                                        local_peaks, _ = find_peaks(local_region, height=region_mean)
                                        
                                        if len(local_peaks) > 0:
                                            peak_heights = local_region[local_peaks]
                                            best_peak_idx = local_peaks[np.argmax(peak_heights)]
                                            global_peak_idx = window_start + best_peak_idx
                                            
                                            min_height_threshold = region_mean + 0.3 * region_std
                                            
                                            if y_values[global_peak_idx] > min_height_threshold:
                                                distances = np.abs(current_peaks - global_peak_idx)
                                                min_distance = np.min(distances)
                                                
                                                if min_distance >= median_interval * 0.65:
                                                    newly_added_peaks.append(global_peak_idx)
                                    except Exception as e:
                                        pass
            
            # 判断是否找到新的漏检峰
            if newly_added_peaks:
                total_added_peaks.extend(newly_added_peaks)
                
                # 将新找到的峰加入到当前峰列表中
                current_peaks = np.sort(np.append(current_peaks, newly_added_peaks))
                
                # 收集新峰周围的区域，供下次迭代使用
                regions_to_check = []
                for new_peak in newly_added_peaks:
                    region_start = max(0, new_peak - search_window)
                    region_end = min(len(y_values), new_peak + search_window)
                    
                    region_peaks = current_peaks[(current_peaks >= region_start) & (current_peaks <= region_end)]
                    if len(region_peaks) >= 3:
                        regions_to_check.append((region_start, region_end, region_peaks))
            else:
                # 如果没有找到新峰，结束迭代
                break
        
        # 合并所有找到的漏检峰
        if total_added_peaks:
            peaks = np.sort(np.append(peaks, total_added_peaks))
        
        return peaks

    def filter_peaks_by_local_minima_diff(self, peaks, y_values, sampling_rate=64, window_size=10, threshold_ratio=0.5):
        """
        基于峰值与其前向局部最小值差值的过滤算法

        参数:
        peaks: 峰值索引数组
        y_values: 波形数据
        sampling_rate: 采样率(Hz)，默认64Hz
        window_size: 局部窗口大小，默认10个数据点
        threshold_ratio: 差值阈值比例，默认0.5（50%）

        返回:
        filtered_peaks: 过滤后的峰值索引数组
        """
        if len(peaks) < 2:
            return peaks

        print(f"开始基于局部最小值差值的峰值过滤，原始峰值数量: {len(peaks)}")

        # 对峰值按时间顺序排序
        sorted_peaks = np.sort(peaks)

        # 计算每个峰与其前向局部最小值的差值
        peak_to_minima_diffs = []

        for peak_idx in sorted_peaks:
            # 向前查找局部最小值
            local_min_idx, local_min_value = self.find_forward_local_minimum(
                peak_idx, y_values, window_size
            )

            if local_min_idx is not None:
                # 计算峰值与局部最小值的差值
                peak_value = y_values[peak_idx]
                diff = peak_value - local_min_value
                peak_to_minima_diffs.append(diff)
                print(f"峰值 {peak_idx}: 峰值={peak_value:.3f}, 局部最小值={local_min_value:.3f} (位置{local_min_idx}), 差值={diff:.3f}")
            else:
                # 如果找不到局部最小值，使用一个较大的差值以避免被过滤
                peak_to_minima_diffs.append(float('inf'))
                print(f"峰值 {peak_idx}: 未找到前向局部最小值，保留该峰值")

        # 如果没有有效的差值，返回原始峰值
        valid_diffs = [diff for diff in peak_to_minima_diffs if diff != float('inf')]
        if not valid_diffs:
            print("未找到有效的峰值-最小值差值，保留所有峰值")
            return peaks

        # 计算差值的最大值
        max_diff = max(valid_diffs)
        print(f"峰值-最小值差值的最大值: {max_diff:.3f}")

        # 计算阈值
        threshold = max_diff * threshold_ratio
        print(f"过滤阈值 ({threshold_ratio*100}% of max): {threshold:.3f}")

        # 过滤峰值
        filtered_peaks = []
        removed_peaks = []

        for i, peak_idx in enumerate(sorted_peaks):
            diff = peak_to_minima_diffs[i]

            if diff >= threshold:
                filtered_peaks.append(peak_idx)
                print(f"保留峰值 {peak_idx}: 差值 {diff:.3f} >= 阈值 {threshold:.3f}")
            else:
                removed_peaks.append(peak_idx)
                print(f"移除峰值 {peak_idx}: 差值 {diff:.3f} < 阈值 {threshold:.3f}")

        if removed_peaks:
            print(f"被移除的峰值索引: {removed_peaks}")

        return np.array(filtered_peaks)

    def find_forward_local_minimum(self, peak_idx, y_values, window_size):
        """
        向前查找局部最小值

        参数:
        peak_idx: 峰值索引
        y_values: 波形数据
        window_size: 搜索窗口大小

        返回:
        (min_idx, min_value): 局部最小值的索引和值，如果未找到则返回(None, None)
        """
        data_length = len(y_values)

        # 确定搜索范围：从峰值向前搜索window_size个点
        search_start = peak_idx + 1
        search_end = min(peak_idx + window_size + 1, data_length)

        if search_start >= data_length:
            return None, None

        # 在搜索范围内找到所有局部最小值
        local_minima = []

        for i in range(search_start, search_end):
            # 检查边界
            if i <= 0 or i >= data_length - 1:
                continue

            # 检查是否是局部最小值（比左右两个点都小）
            if y_values[i] < y_values[i-1] and y_values[i] < y_values[i+1]:
                local_minima.append((i, y_values[i]))

        # 如果找到局部最小值，返回最小的那个
        if local_minima:
            # 按值排序，选择最小的
            local_minima.sort(key=lambda x: x[1])
            return local_minima[0]

        # 如果没有找到局部最小值，返回搜索范围内的最小值
        if search_start < search_end:
            min_idx = search_start
            min_value = y_values[search_start]

            for i in range(search_start + 1, search_end):
                if y_values[i] < min_value:
                    min_value = y_values[i]
                    min_idx = i

            return min_idx, min_value

        return None, None

    def pipeline(self):
        """
        执行完整的峰值检测流程
        
        返回:
        peaks: 检测到的峰值索引数组
        """
        
        # 步骤1: 初步检测峰值
        peaks = self.detect_peaks(self.signal, sampling_rate=self.sampling_rate)
        print(f"1 {len(peaks)} 个J点")
        
        # 步骤2: 优化J点检测，解决J峰double问题和其他检测问题
        if len(peaks) > 0:
            peaks = self.refine_j_points(peaks, self.signal, sampling_rate=self.sampling_rate)
            print(f"2 {len(peaks)} 个J点")
        # 步骤6: 最终检查，检测并修复漏检的J峰
        if len(peaks) > 0:
            peaks = self.detect_missed_j_peaks(peaks, self.signal, sampling_rate=self.sampling_rate)
            print(f"6 {len(peaks)} 个J点")

        # 步骤3: 验证和优化J峰
        if len(peaks) > 0:
            peaks = self.validate_and_optimize_j_peaks(peaks, self.signal, sampling_rate=self.sampling_rate)
            print(f"3 {len(peaks)} 个J点")
        # 步骤4: 根据局部最高点优化J峰位置
        if len(peaks) > 0:
            peaks = self.refine_j_peaks_by_local_maxima(peaks, self.signal, sampling_rate=self.sampling_rate)
            print(f"4 {len(peaks)} 个J点")
        # 步骤5: 全局分析J-J间隔，找出漏检的J峰
        if len(peaks) > 0:
            peaks = self.analyze_and_fix_global_jj_intervals(peaks, self.signal, sampling_rate=self.sampling_rate)
            print(f"5 {len(peaks)} 个J点")


        # 保存结果
        self.peaks = peaks
        return peaks

    def find_adjacent_valleys(self, y_values, peak_index, max_search_range=15, min_distance=2, min_amplitude_diff=0.7):
        """
        寻找波峰前后的波谷（I和K点）

        参数:
        y_values: 波形数据的Y值
        peak_index: 波峰的索引
        max_search_range: 搜索范围，默认为15个样本点
        min_distance: 波谷与波峰的最小距离，用于过滤近距离噪声
        min_amplitude_diff: 波峰与波谷之间的最小幅值差占比，相对于全局幅值范围

        返回:
        prev_valley: 前波谷索引(I点)
        next_valley: 后波谷索引(K点)
        """
        data_length = len(y_values)
        peak_value = y_values[peak_index]

        # 计算全局统计信息
        global_min = np.min(y_values)
        global_max = np.max(y_values)
        global_range = global_max - global_min

        # 计算最小有效幅值差（保留用于未来扩展）
        _ = global_range * min_amplitude_diff

        # ===== 寻找前波谷(I点) =====
        # 确保搜索范围不超出数组边界
        prev_search_start = max(0, peak_index - max_search_range)

        # 存储所有候选I点
        prev_candidates = []

        # 找出所有局部极小值作为候选I点
        for i in range(peak_index - min_distance, prev_search_start - 1, -1):
            if i <= 0 or i >= data_length - 1:
                continue

            # 检查是否是局部极小值
            if y_values[i] < y_values[i-1] and y_values[i] < y_values[i+1]:
                # 波谷应该低于波峰
                if y_values[i] < peak_value:
                    prev_candidates.append(i)

        # 如果没有找到局部极小值，找出搜索范围内的最低点
        if not prev_candidates:
            min_value = float('inf')
            min_pos = prev_search_start

            for i in range(peak_index - min_distance, prev_search_start - 1, -1):
                if i >= 0 and y_values[i] < min_value:
                    min_value = y_values[i]
                    min_pos = i

            prev_candidates.append(min_pos)

        # ===== 寻找后波谷(K点) =====
        # 确保搜索范围不超出数组边界
        next_search_end = min(data_length - 1, peak_index + max_search_range)

        # 存储所有候选K点
        next_candidates = []

        # 找出所有局部极小值作为候选K点
        for i in range(peak_index + min_distance, next_search_end + 1):
            if i <= 0 or i >= data_length - 1:
                continue

            # 检查是否是局部极小值
            if y_values[i] < y_values[i-1] and y_values[i] < y_values[i+1]:
                # 波谷应该低于波峰
                if y_values[i] < peak_value:
                    next_candidates.append(i)

        # 如果没有找到局部极小值，找出搜索范围内的最低点
        if not next_candidates:
            min_value = float('inf')
            min_pos = next_search_end

            for i in range(peak_index + min_distance, next_search_end + 1):
                if i < data_length and y_values[i] < min_value:
                    min_value = y_values[i]
                    min_pos = i

            next_candidates.append(min_pos)

        # 优化策略1: 使用复合评分系统选择I点
        if len(prev_candidates) > 1:
            # 找出最低的I点及其值
            min_i_idx = min(prev_candidates, key=lambda idx: y_values[idx])
            min_i_value = y_values[min_i_idx]

            # 设置高度相似性阈值（占信号范围的百分比）
            height_similarity_threshold = 0.05 * global_range

            # 找出所有与最低点高度相似的点
            similar_candidates = []
            for idx in prev_candidates:
                if abs(y_values[idx] - min_i_value) < height_similarity_threshold:
                    similar_candidates.append(idx)

            if len(similar_candidates) > 1:
                # 如果有多个高度相似的点，优先选择距离J点较近的
                prev_valley = max(similar_candidates, key=lambda idx: idx)  # 选择离J点最近的点
            else:
                # 如果没有多个高度相似的点，选择最低点
                prev_valley = min_i_idx
        else:
            # 只有一个候选点，直接选择
            prev_valley = prev_candidates[0]

        # 优化策略1: 使用复合评分系统选择K点
        if len(next_candidates) > 1:
            # 找出最低的K点及其值
            min_k_idx = min(next_candidates, key=lambda idx: y_values[idx])
            min_k_value = y_values[min_k_idx]

            # 设置高度相似性阈值（占信号范围的百分比）
            height_similarity_threshold = 0.05 * global_range

            # 找出所有与最低点高度相似的点
            similar_candidates = []
            for idx in next_candidates:
                if abs(y_values[idx] - min_k_value) < height_similarity_threshold:
                    similar_candidates.append(idx)

            if len(similar_candidates) > 1:
                # 如果有多个高度相似的点，优先选择距离J点较近的
                next_valley = min(similar_candidates, key=lambda idx: idx)  # 选择离J点最近的点
            else:
                # 如果没有多个高度相似的点，选择最低点
                next_valley = min_k_idx
        else:
            # 只有一个候选点，直接选择
            next_valley = next_candidates[0]

        return prev_valley, next_valley

class SignalPeakProcessor:
    """
    信号峰值处理器 - 信号处理pipeline

    负责信号的峰值检测、特征计算和自动优化的完整流程。
    主要功能：
    1. 自动峰值检测和优化
    2. 特征计算和保存
    3. 调用FlawnessDiscriminator进行自动修正
    """
    def __init__(self, file_manager=None, signal1=None, signal2=None):
        """
        初始化信号峰值处理器

        参数:
        file_manager: FileManager实例，用于文件管理
        signal1: 第一个信号数组（可选，如果直接提供信号数据）
        signal2: 第二个信号数组（可选，ECG参考）
        """
        # 文件管理器
        self.file_manager = file_manager
        self.current_filename = ""

        # 数据存储
        self.signal1 = signal1
        self.signal2 = signal2
        self.current_peaks = []
        self.marked_peaks = {}  # 键：峰值索引，值：是否为真实峰值（True/False）
        self.peak_features = {}  # 键：峰值索引，值：特征向量 [f1, f2, f3, f4, f5, f6]
        self.peak_heights = {}  # 存储峰值高度
        self.newly_added_peaks = set()  # 用户新添加的点的集合

        # 创建特征计算器
        self.feature_calculator = FeatureCalculator()

        # 如果提供了信号，自动检测峰值
        if self.signal1 is not None:
            self.auto_detect_peaks()

    def load_current_file(self, file_idx):
        """加载指定索引的文件数据"""
        if not self.file_manager or file_idx >= self.file_manager.get_file_count():
            return False

        # 使用FileManager加载信号数据
        self.signal1, self.signal2, success = self.file_manager.load_signal_data(file_idx)
        if not success:
            return False

        self.current_filename = self.file_manager.get_filename(file_idx)

        # 处理信号
        success = self.process_signal(self.signal1, self.signal2, self.current_filename)
        return success

    def auto_detect_peaks(self):
        """自动检测峰值"""
        if self.signal1 is None:
            print("错误：没有信号数据可处理")
            return
            
        # 使用PeakDetector获取峰值
        detector = PeakDetector(self.signal1, sampling_rate=64)
        peaks = detector.pipeline()
        
        # 如果没有检测到足够的峰值，尝试改进方法
        if len(peaks) < 15:
            # 再次调用detect_peaks函数
            peaks = detector.detect_peaks(self.signal1, sampling_rate=64)
            
            # 如果仍然不足，使用基础方法
            if len(peaks) < 15:
                # 使用与visualize_features.py相同的参数
                peaks, _ = find_peaks(self.signal1, height=np.mean(self.signal1), distance=40, prominence=0.5)
        
        # 将检测到的峰值转换为列表，去重并排序
        unique_peaks = sorted(list(set(peaks.tolist())))
        self.current_peaks = unique_peaks
        
        # 初始化所有峰值的标记状态为真
        for peak in self.current_peaks:
            self.marked_peaks[peak] = True
            # 记录峰值高度
            if peak < len(self.signal1):
                self.peak_heights[peak] = self.signal1[peak]

        # 计算峰值特征（在过滤后重新计算）
        if len(self.current_peaks) >= 2:
            self.calculate_peak_features()

    def auto_run_discriminator(self):
        """自动运行鉴别器进行检查和修正"""

        # 检查init文件是否存在，如果不存在则创建
        if self.file_manager:
            base_name = os.path.splitext(self.current_filename)[0]
            init_file_path = os.path.join(self.file_manager.output_folder, f"{base_name}-init.txt")

            if not os.path.exists(init_file_path):
                # 保存初始特征到init文件
                self.save_peaks_with_features(target_file=init_file_path)
        else:
            print("没有文件管理器，跳过初始文件保存")
        
        # 无论是否存在峰值文件，都运行鉴别器进行检查        
        # 首先保存当前状态
        original_peaks = self.current_peaks.copy()
        original_marked_peaks = self.marked_peaks.copy()
        
        # 运行鉴别器
        discriminator = FlawnessDiscriminator(self)

        # 加载文件时调用，不更新图表
        changes_made = discriminator.apply_corrections(update_plot=False)
        
        # 比较检查前后的状态
        new_false_peaks = set()  # 新标记为假的峰值
        new_peaks = set()  # 新添加的峰值
        
        # 查找新标记为假的峰值
        for peak in original_peaks:
            if peak in original_marked_peaks and original_marked_peaks[peak] and \
               peak in self.marked_peaks and not self.marked_peaks[peak]:
                new_false_peaks.add(peak)
        
        # 查找新添加的峰值
        for peak in self.current_peaks:
            if peak not in original_peaks:
                new_peaks.add(peak)
                
        # 显示更改信息
        if new_false_peaks:
            print(f"已将{len(new_false_peaks)}个峰值标记为假峰值: {sorted(new_false_peaks)}")
        
        if new_peaks:
            print(f"已添加{len(new_peaks)}个新峰值: {sorted(new_peaks)}")
            
        if not new_false_peaks and not new_peaks:
            print("自动检查未发现需要修改的峰值")
        
        # 如果有更改，计算新特征并保存
        if new_false_peaks or new_peaks:
            self.calculate_peak_features()
            # 保存到FP文件
            if self.file_manager:
                base_name = os.path.splitext(self.current_filename)[0]
                fp_file_path = os.path.join(self.file_manager.output_folder, f"{base_name}-FP.txt")
                self.save_peaks_with_features(target_file=fp_file_path)
            else:
                print("没有文件管理器，跳过文件保存")
            
        return changes_made

    def get_safe_output_path(self, original_path):
        """
        生成安全的输出文件路径，避免覆盖已存在的文件
        对于包含标签的文件名，序号会插入到标签之后

        参数:
        original_path: 原始文件路径

        返回:
        str: 安全的文件路径
        """
        if not os.path.exists(original_path):
            return original_path

        # 分离目录、文件名和扩展名
        dir_path = os.path.dirname(original_path)
        filename = os.path.basename(original_path)
        name_part, ext = os.path.splitext(filename)

        counter = 1

        # 循环查找可用的文件名
        while True:
            new_name = self._insert_counter_after_labels(name_part, counter)
            new_path = os.path.join(dir_path, f"{new_name}{ext}")

            if not os.path.exists(new_path):
                print(f"文件 {filename} 已存在，使用新文件名: {new_name}{ext}")
                return new_path
            counter += 1

            # 防止无限循环，最多尝试20次
            if counter > 20:
                print(f"警告：无法找到可用的文件名，将覆盖原文件: {original_path}")
                return original_path

    def _insert_counter_after_labels(self, name_part, counter):
        """
        在文件名的标签之后插入计数器

        例如：
        gain1-96-61-feature -> gain1-96-61_1-feature
        gain2-130-85-init -> gain2-130-85_1-init
        gain3-140-90-J -> gain3-140-90_1-J
        gain1-96-61_1-feature -> gain1-96-61_2-feature (已有序号的情况)
        """
        import re

        # 首先检查是否已经包含序号，如果有则移除旧序号
        # 匹配模式：gain数字-数字-数字_数字-后缀
        existing_counter_pattern = r'^(gain\d+-\d+-\d+)_\d+(-.*?)$'
        existing_match = re.match(existing_counter_pattern, name_part)

        if existing_match:
            # 如果已经有序号，移除旧序号，使用新序号
            prefix = existing_match.group(1)  # gain1-96-61
            suffix = existing_match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"

        # 匹配模式：gain数字-数字-数字-后缀（没有序号的情况）
        pattern = r'^(gain\d+-\d+-\d+)(-.*?)$'
        match = re.match(pattern, name_part)

        if match:
            # 如果匹配到标签格式，在标签后插入计数器
            prefix = match.group(1)  # gain1-96-61
            suffix = match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"
        else:
            # 如果不匹配标签格式，使用原来的方式
            return f"{name_part}_{counter}"

    def calculate_peak_features(self):
        """计算所有峰值的特征"""
        if not self.current_peaks or len(self.current_peaks) < 2:
            print("峰值数量不足，无法计算特征")
            return
        
        # 过滤掉标记为假的点，只计算有效点的特征
        valid_peaks = [peak for peak in self.current_peaks 
                       if peak not in self.marked_peaks or self.marked_peaks[peak]]
        
        if len(valid_peaks) < 2:
            print("有效峰值数量不足，无法计算特征")
            return
            
        # 使用特征计算器计算特征
        # 传入当前所有峰值，计算时跳过标记为假的点
        features = self.feature_calculator.calculate_peak_features(
            self.signal1, 
            self.current_peaks, 
            self.peak_heights,
            self.marked_peaks
        )
        
        # 更新特征，保留标记为假的点的原始特征
        for peak, feature_values in features.items():
            # 如果是有效点或没有特征，更新特征
            if peak not in self.marked_peaks or self.marked_peaks[peak] or peak not in self.peak_features:
                self.peak_features[peak] = feature_values

    def save_peaks_with_features(self, file_idx=None, target_file=None, target_file_type='peaks'):
        """
        保存峰值及其特征到文件

        参数:
        file_idx: 文件索引（如果使用FileManager保存）
        target_file: 目标文件路径（可选，用于直接指定文件路径）
        target_file_type: 目标文件类型 ('peaks', 'fp', 'j')

        返回:
        bool: 保存是否成功
        """
        if not self.current_peaks:
            print("没有峰值数据可保存")
            return False

        # 如果指定了target_file，使用FileManager的直接保存方法
        if target_file and self.file_manager and file_idx is not None:
            return self.file_manager.save_peaks_data(
                file_idx,
                self.current_peaks,
                self.marked_peaks,
                self.peak_features,
                self.peak_heights,
                target_file_type,
                target_file
            )
        elif self.file_manager and file_idx is not None:
            # 使用FileManager的标准保存方法
            return self.file_manager.save_peaks_data(
                file_idx,
                self.current_peaks,
                self.marked_peaks,
                self.peak_features,
                self.peak_heights,
                target_file_type
            )
        else:
            # 如果没有FileManager或file_idx，直接保存到指定文件
            if target_file:
                try:
                    # 防覆盖机制：如果文件已存在，生成新的文件名
                    safe_target_file = self.get_safe_output_path(target_file)

                    with open(safe_target_file, 'w') as f:
                        for peak in sorted(self.current_peaks):
                            # 获取峰值高度
                            height = 0
                            if peak < len(self.signal1):
                                height = self.signal1[peak]
                            elif peak in self.peak_heights:
                                height = self.peak_heights[peak]

                            # 获取标记状态
                            if peak in self.marked_peaks:
                                is_true_peak = 1 if self.marked_peaks[peak] else 0
                                if isinstance(self.marked_peaks[peak], int) and self.marked_peaks[peak] == 2:
                                    is_true_peak = 2
                            else:
                                is_true_peak = 1  # 默认为真

                            # 获取特征值
                            features = ["NA", "NA", "NA", "NA", "NA", "NA"]  # 默认特征
                            if peak in self.peak_features:
                                features = self.peak_features[peak]

                            # 格式化输出行
                            feature_str = ""
                            for feature in features:
                                if feature == "NA":
                                    feature_str += " NA"
                                else:
                                    feature_str += f" {float(feature):.2f}"

                            f.write(f"{peak} {int(height)} {is_true_peak}{feature_str}\n")

                    return True
                except Exception as e:
                    print(f"保存峰值数据失败: {e}")
                    return False
            else:
                print("没有指定保存文件路径")
                return False

    def update_peak_mark(self, peak_idx, is_true_peak):
        """
        更新峰值的标记状态
        
        参数:
        peak_idx: 峰值索引
        is_true_peak: 是否为真实峰值
        """
        self.marked_peaks[peak_idx] = is_true_peak

    def process_signal(self, signal1, signal2=None, filename=""):
        """
        处理单个信号的完整pipeline

        参数:
        signal1: 主信号数据
        signal2: 参考信号数据（可选）
        filename: 文件名（用于保存）

        返回:
        bool: 处理是否成功
        """
        try:
            # 设置信号数据
            self.signal1 = signal1
            self.signal2 = signal2 if signal2 is not None else np.zeros_like(signal1)
            self.current_filename = filename

            # 重置状态
            self.current_peaks = []
            self.marked_peaks = {}
            self.peak_features = {}
            self.peak_heights = {}
            self.newly_added_peaks = set()

            print(f"开始处理信号: {filename}")

            # 步骤1: 自动检测峰值
            self.auto_detect_peaks()
            print(f"初始检测到 {len(self.current_peaks)} 个峰值")

            # 记录峰值高度
            for peak in self.current_peaks:
                if peak < len(self.signal1):
                    self.peak_heights[peak] = self.signal1[peak]

            # 步骤2: 计算初始特征
            self.calculate_peak_features()

            # 步骤3: 自动运行鉴别器进行检查和修正
            self.auto_run_discriminator()

            return True

        except Exception as e:
            print(f"处理信号时出错: {e}")
            import traceback
            traceback.print_exc()
            return False

    def next_file(self, event=None):
        """切换到下一个文件"""
        if not hasattr(self, 'current_file_idx'):
            self.current_file_idx = 0

        next_idx = self.file_manager.navigate_to_next(self.current_file_idx)
        if next_idx is not None:
            self.current_file_idx = next_idx
            print(f"切换到文件 {self.current_file_idx + 1}/{self.file_manager.get_file_count()}")
            if self.load_current_file(self.current_file_idx):
                if hasattr(self, 'plot_manager'):
                    self.plot_manager.update_plot()
                return True
            else:
                print("加载下一个文件失败")
                return False
        else:
            print("已经是最后一个文件")
            return False

    def prev_file(self, event=None):
        """切换到上一个文件"""
        if not hasattr(self, 'current_file_idx'):
            self.current_file_idx = 0

        prev_idx = self.file_manager.navigate_to_prev(self.current_file_idx)
        if prev_idx is not None:
            self.current_file_idx = prev_idx
            print(f"切换到文件 {self.current_file_idx + 1}/{self.file_manager.get_file_count()}")
            if self.load_current_file(self.current_file_idx):
                if hasattr(self, 'plot_manager'):
                    self.plot_manager.update_plot()
                return True
            else:
                print("加载上一个文件失败")
                return False
        else:
            print("已经是第一个文件")
            return False

    def reset_to_init(self, event=None):
        """重置到初始状态（显示-init文件的结果）"""
        if not hasattr(self, 'current_file_idx'):
            return

        # 获取init文件路径
        base_name = os.path.splitext(self.current_filename)[0]
        init_file_path = os.path.join(self.file_manager.output_folder, f"{base_name}-init.txt")

        if os.path.exists(init_file_path):
            # 加载init文件的峰值数据
            self.load_peaks_from_file(init_file_path)
            if hasattr(self, 'plot_manager'):
                self.plot_manager.update_plot()
            print(f"已重置到初始状态: {init_file_path}")
        else:
            print("初始文件不存在，重新运行初始检测")
            # 重新运行初始检测
            self.auto_detect_peaks()
            self.calculate_peak_features()
            if hasattr(self, 'plot_manager'):
                self.plot_manager.update_plot()

    def auto_check_peaks(self, event=None):
        """运行自动检查（显示-J文件的结果）"""
        if not hasattr(self, 'current_file_idx'):
            return

        # 获取J文件路径
        base_name = os.path.splitext(self.current_filename)[0]
        j_file_path = os.path.join(self.file_manager.output_folder, f"{base_name}-J.txt")

        if os.path.exists(j_file_path):
            # 加载J文件的峰值数据
            self.load_peaks_from_file(j_file_path)
            if hasattr(self, 'plot_manager'):
                self.plot_manager.update_plot()
            print(f"已加载自动检查结果: {j_file_path}")
        else:
            print("自动检查文件不存在，运行鉴别器")
            # 运行鉴别器
            self.auto_run_discriminator()
            if hasattr(self, 'plot_manager'):
                self.plot_manager.update_plot()

    def load_peaks_from_file(self, file_path):
        """从文件加载峰值数据"""
        try:
            self.current_peaks = []
            self.marked_peaks = {}
            self.peak_features = {}
            self.peak_heights = {}

            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    parts = line.split()
                    if len(parts) >= 3:
                        peak_idx = int(parts[0])
                        height = float(parts[1])
                        is_true = int(parts[2])

                        self.current_peaks.append(peak_idx)
                        self.peak_heights[peak_idx] = height

                        # 根据标记设置峰值状态
                        if is_true == 1:
                            self.marked_peaks[peak_idx] = True
                        elif is_true == 0:
                            self.marked_peaks[peak_idx] = False
                        elif is_true == 2:
                            self.marked_peaks[peak_idx] = 2  # 用户添加的点

                        # 解析特征值
                        if len(parts) > 3:
                            features = []
                            for i in range(3, min(9, len(parts))):  # 最多6个特征
                                try:
                                    if parts[i] == "NA":
                                        features.append("NA")
                                    else:
                                        features.append(float(parts[i]))
                                except ValueError:
                                    features.append("NA")
                            self.peak_features[peak_idx] = features

            # 排序峰值
            self.current_peaks.sort()

        except Exception as e:
            print(f"加载峰值文件失败: {e}")

    def run(self):
        """运行主程序 - 作为整个程序的流程控制器"""

        if not self.file_manager or self.file_manager.get_file_count() == 0:
            print("错误：输入文件夹中没有找到txt文件")
            input("按回车键返回主菜单...")
            return

        # 初始化文件索引
        self.current_file_idx = 0

        # 加载第一个文件
        if not self.load_current_file(self.current_file_idx):
            print("错误：无法加载第一个文件")
            input("按回车键返回主菜单...")
            return

        # 创建绘图管理器并显示
        self.plot_manager = PlotManager(self)
        self.plot_manager.setup_plot()
        self.plot_manager.update_plot()
        plt.show()

class FlawnessDiscriminator:
    """
    波形检测结果鉴别器，用于识别误报和漏检的峰值，并提供修正功能
    """
    def __init__(self, signal_processor):
        """
        初始化鉴别器

        参数:
        signal_processor: SignalPeakProcessor实例，包含信号数据和峰值信息
        """
        self.signal_learner = signal_processor
        self.signal = signal_processor.signal1
        self.false_positive_peaks = []  # 存储识别出的误报峰值
        self.missed_peaks = []  # 存储识别出的漏检峰值位置
        self.added_missed_peaks = []  # 存储为漏检添加的新峰值
        
        # 用于在漏检位置寻找波峰的参数
        self.search_window = 100  # 搜索窗口大小
        self.min_peak_height = 0  # 最小峰值高度，将根据信号动态调整
        self.min_peak_prominence = 0.3  # 最小峰值突出度

    def analyze_peaks_for_fp(self):
        """
        专门用于误报分析的方法，识别可能的误报峰值
        从原analyze_peaks方法中提取的误报检测逻辑
        """
        if not self.signal_learner.current_peaks or len(self.signal_learner.current_peaks) < 3:
            return False

        # 清空之前的结果
        self.false_positive_peaks = []

        # 使用所有峰值进行误报分析
        all_peaks = sorted(self.signal_learner.current_peaks)

        if len(all_peaks) < 3:
            return False

        # 获取所有峰值及其特征
        features = {}

        # 收集所有峰值的特征
        for peak in all_peaks:
            if peak in self.signal_learner.peak_features:
                # 确保特征是数值类型
                peak_features = []
                for f in self.signal_learner.peak_features[peak]:
                    try:
                        if f == "NA":
                            peak_features.append(0.0)  # 将NA转换为0
                        else:
                            peak_features.append(float(f))
                    except (ValueError, TypeError):
                        peak_features.append(0.0)

                # 确保特征列表长度为6
                while len(peak_features) < 6:
                    peak_features.append(0.0)

                features[peak] = peak_features

        if not features:
            return False

        # 获取有效峰值（未标记为假的点）
        valid_peaks = [peak for peak in all_peaks
                      if peak not in self.signal_learner.marked_peaks or self.signal_learner.marked_peaks[peak]]

        # 对峰值按位置排序
        sorted_peaks = sorted(features.keys())
        peak_to_position = {peak: i for i, peak in enumerate(sorted_peaks)}
        max_position = len(sorted_peaks) - 1

        # 创建一个辅助函数，用于获取有效的前后索引
        def get_valid_feature(peaks, pos, offset, feature_idx):
            """
            获取有效的特征值，跳过标记为假的点

            参数:
            peaks: 峰值列表
            pos: 当前位置
            offset: 偏移量（正数为后，负数为前）
            feature_idx: 特征索引

            返回:
            feature_value: 有效的特征值
            """
            target_pos = pos + offset
            while 0 <= target_pos <= max_position:
                target_peak = peaks[target_pos]
                # 检查是否是有效点
                if target_peak not in self.signal_learner.marked_peaks or self.signal_learner.marked_peaks[target_peak]:
                    return features[target_peak][feature_idx]
                # 如果是无效点，继续向指定方向移动
                target_pos += (1 if offset > 0 else -1)

            # 如果没有找到有效点，返回默认值
            return 0.0

        # 初始化各特征的误报集合
        f1_warning_FP = set()
        f2_warning_FP = set()
        f4_warning_FP = set()
        f5_warning_FP = set()

        # 处理特征1：相邻时间差的局部相对偏差 - 纯误报检测规则
        for peak in sorted_peaks:
            # 跳过已标记为假的点（用于误报检测）
            if peak in self.signal_learner.marked_peaks and not self.signal_learner.marked_peaks[peak]:
                continue

            pos = peak_to_position[peak]
            if pos < 1 or pos >= max_position:
                continue  # 没有足够的前后索引

            current = features[peak][0]  # 特征1

            # 获取前一个有效点的特征
            prev1 = get_valid_feature(sorted_peaks, pos, -1, 0)

            # 获取后一个有效点的特征
            next1 = get_valid_feature(sorted_peaks, pos, 1, 0)

            # 获取后两个有效点的特征
            next2 = get_valid_feature(sorted_peaks, pos, 2, 0)

            # 纯误报检测规则
            if current > 0.2 and prev1 > 0.2 and next1 > 0.6:
                f1_warning_FP.add(peak)
            if current > 0.7 and prev1 < 0.4 and next1 > 0.7:
                f1_warning_FP.add(peak)
            if current > 0.2 and prev1 > 0.6 and next1 > 0.2:
                f1_warning_FP.add(peak)
            if current > 0.7 and prev1 > 0.7 and next1 < 0.4:
                f1_warning_FP.add(peak)
            if prev1 > 0.45 and next1 > 0.45:
                f1_warning_FP.add(peak)

            # doubleFP检查
            if pos + 3 <= max_position:
                next3 = get_valid_feature(sorted_peaks, pos, 3, 0)
                if current > 0.45 and next1 < 0.3 and next2 < 0.3 and next3 > 0.45:
                    # 找到实际的峰值索引
                    if pos + 1 <= max_position and pos + 2 <= max_position:
                        f1_warning_FP.add(sorted_peaks[pos + 1])
                        f1_warning_FP.add(sorted_peaks[pos + 2])

        # 处理特征2：滑动窗口内的时间差变异系数
        for peak in sorted_peaks:
            # 跳过已标记为假的点（用于误报检测）
            if peak in self.signal_learner.marked_peaks and not self.signal_learner.marked_peaks[peak]:
                continue

            pos = peak_to_position[peak]
            if pos < 2 or pos > max_position - 2:
                continue  # 没有足够的前后索引

            current = features[peak][1]  # 特征2

            # singleFP检查
            if current > 0.15:
                if (pos - 1 >= 0 and pos + 1 <= max_position):
                    prev1 = get_valid_feature(sorted_peaks, pos, -1, 1)
                    next1 = get_valid_feature(sorted_peaks, pos, 1, 1)
                    if prev1 > 0.15 and next1 > 0.15 and current > 0.15:
                        f2_warning_FP.add(peak)

            # doubleFP检查
            if current > 0.3 and pos + 5 <= max_position:
                next1 = get_valid_feature(sorted_peaks, pos, 1, 1)
                next2 = get_valid_feature(sorted_peaks, pos, 2, 1)
                next3 = get_valid_feature(sorted_peaks, pos, 3, 1)
                next4 = get_valid_feature(sorted_peaks, pos, 4, 1)
                next5 = get_valid_feature(sorted_peaks, pos, 5, 1)

                if next1 > 0.3 and next2 > 0.3 and next3 > 0.3 and next4 > 0.3 and next5 > 0.3:
                    if pos + 2 <= max_position and pos + 3 <= max_position:
                        f2_warning_FP.add(sorted_peaks[pos + 2])
                        f2_warning_FP.add(sorted_peaks[pos + 3])

        # 处理特征4：时间差趋势的局部一致性
        for peak in sorted_peaks:
            # 跳过已标记为假的点（用于误报检测）
            if peak in self.signal_learner.marked_peaks and not self.signal_learner.marked_peaks[peak]:
                continue

            pos = peak_to_position[peak]
            if pos + 2 > max_position:
                continue  # 没有足够的后续索引

            current = features[peak][3]  # 特征4
            prev1 = get_valid_feature(sorted_peaks, pos, -1, 3) if pos > 0 else 0
            prev2 = get_valid_feature(sorted_peaks, pos, -2, 3) if pos > 1 else 0
            next1 = get_valid_feature(sorted_peaks, pos, 1, 3) if pos + 1 <= max_position else 0
            next2 = get_valid_feature(sorted_peaks, pos, 2, 3) if pos + 2 <= max_position else 0
            next3 = get_valid_feature(sorted_peaks, pos, 3, 3) if pos + 3 <= max_position else 0
            next4 = get_valid_feature(sorted_peaks, pos, 4, 3) if pos + 4 <= max_position else 0

            # singleFP检查
            if current <= 0 and next1 <= 0.08 and prev1 > 0:  # 偏右
                f4_warning_FP.add(peak)
            if current >= 0 and next1 <= 0:
                f4_warning_FP.add(peak)
            if current > 0 and next1 < 0 and prev1 < 0:
                f4_warning_FP.add(peak)
            if prev1 < 0.4 and next1 < 0.4:
                f4_warning_FP.add(peak)
            if prev1 < 0 and next1 > 0:
                f4_warning_FP.add(peak)
            if current < 0 and next1 < 0:
                f4_warning_FP.add(peak)
            if current < 0.4 and next1 < 0.2:
                f4_warning_FP.add(peak)
            if current > next1 and current > next2 and current < prev2 and current < next2:
                f4_warning_FP.add(peak)

            # doubleFP检查
            if (current < 0.39 and next1 < 0.39 and next2 > 0.15 and
                pos + 3 <= max_position and pos + 4 <= max_position and
                next3 < 0 and next4 < 0):
                f4_warning_FP.add(sorted_peaks[pos + 2])
                f4_warning_FP.add(sorted_peaks[pos + 3])

        # 处理特征5和6：峰间信号长度的全局相对比
        # 初始化doubleFP临时集合
        f5_double_temp = set()
        f6_double_temp = set()

        # 初始化interFP集合
        f5_inter_FP = set()
        f6_inter_FP = set()

        for peak in sorted_peaks:
            # 跳过已标记为假的点（用于误报检测）
            if peak in self.signal_learner.marked_peaks and not self.signal_learner.marked_peaks[peak]:
                continue

            pos = peak_to_position[peak]
            if pos < 1 or pos >= max_position:
                continue  # 没有足够的前后索引

            current5 = float(features[peak][4])  # 特征5
            current6 = float(features[peak][5])  # 特征6
            sum_56 = current5 + current6

            # doubleFP检查
            if pos + 2 <= max_position:
                next5 = float(features[sorted_peaks[pos + 1]][4])
                next6 = float(features[sorted_peaks[pos + 1]][5])
                next2_5 = float(features[sorted_peaks[pos + 2]][4])
                next2_6 = float(features[sorted_peaks[pos + 2]][5])

                if current5 < 0.5 and next5 < 0.5 and next2_5 < 0.5:
                    f5_double_temp.add(sorted_peaks[pos + 1])
                    f5_double_temp.add(sorted_peaks[pos + 2])

                if current6 < 0.5 and next6 < 0.5 and next2_6 < 0.5:
                    f6_double_temp.add(sorted_peaks[pos])
                    f6_double_temp.add(sorted_peaks[pos + 1])

            # singleFP检查：局部极小值
            if 0 < pos < max_position:
                prev_sum = float(features[sorted_peaks[pos-1]][4]) + float(features[sorted_peaks[pos-1]][5])
                next_sum = float(features[sorted_peaks[pos+1]][4]) + float(features[sorted_peaks[pos+1]][5])

                if sum_56 <= prev_sum and sum_56 <= next_sum:
                    if (current5 <= 0.55 and current6 >= 0.45) or (current6 <= 0.55 and current5 >= 0.45):
                        f5_warning_FP.add(peak)
                        if abs(prev_sum - sum_56) <= 0.02:
                            f5_warning_FP.add(sorted_peaks[pos-1])
                        if abs(next_sum - sum_56) <= 0.02:
                            f5_warning_FP.add(sorted_peaks[pos+1])

        # doubleFP交集处理
        f5_warning_FP.update(f5_double_temp & f6_double_temp)

        # interFP检查：处理所有特征的interFP规则
        f1_inter_FP = set()
        f2_inter_FP = set()
        f4_inter_FP = set()

        for peak in sorted_peaks:
            pos = peak_to_position[peak]

            # 确保有足够的前后点进行检查
            if pos < 2 or pos + 2 > max_position:
                continue

            # 获取当前点及前后点的所有特征值
            current1 = float(features[peak][0])  # 特征1
            current4 = float(features[peak][3])  # 特征4
            current5 = float(features[peak][4])  # 特征5
            current6 = float(features[peak][5])  # 特征6

            # 获取前后点的特征值
            prev2_1 = float(features[sorted_peaks[pos - 2]][0])
            prev2_2 = float(features[sorted_peaks[pos - 2]][1])
            prev2_5 = float(features[sorted_peaks[pos - 2]][4])

            prev1_1 = float(features[sorted_peaks[pos - 1]][0])
            prev1_2 = float(features[sorted_peaks[pos - 1]][1])
            prev1_4 = float(features[sorted_peaks[pos - 1]][3])
            prev1_5 = float(features[sorted_peaks[pos - 1]][4])
            prev1_6 = float(features[sorted_peaks[pos - 1]][5])

            next1_1 = float(features[sorted_peaks[pos + 1]][0])
            next1_2 = float(features[sorted_peaks[pos + 1]][1])
            next1_4 = float(features[sorted_peaks[pos + 1]][3])
            next1_5 = float(features[sorted_peaks[pos + 1]][4])
            next1_6 = float(features[sorted_peaks[pos + 1]][5])

            next2_1 = float(features[sorted_peaks[pos + 2]][0])
            next2_2 = float(features[sorted_peaks[pos + 2]][1])
            next2_4 = float(features[sorted_peaks[pos + 2]][3])
            next2_5 = float(features[sorted_peaks[pos + 2]][4])
            next2_6 = float(features[sorted_peaks[pos + 2]][5])

            # 特征1的interFP规则检查
            f1_inter_match = False

            # 规则1: p2 n2 > 0.5
            if prev2_1 > 0.5 and next2_1 > 0.5:
                f1_inter_match = True

            # 规则2: c>0.2, p1 p2>0.4, n2>0.5
            elif current1 > 0.2 and prev1_1 > 0.4 and prev2_1 > 0.4 and next2_1 > 0.5:
                f1_inter_match = True

            # 规则3: c p1>0.4,n2>0.5
            elif current1 > 0.4 and prev1_1 > 0.4 and next2_1 > 0.5:
                f1_inter_match = True

            # 规则4: n1 n2>0.4,c>0.2,p2>0.5
            elif next1_1 > 0.4 and next2_1 > 0.4 and current1 > 0.2 and prev2_1 > 0.5:
                f1_inter_match = True

            # 规则5: c n1>0.4,p2>0.5
            elif current1 > 0.4 and next1_1 > 0.4 and prev2_1 > 0.5:
                f1_inter_match = True

            # 规则6: p1 + n1 > 1.3
            elif prev1_1 + next1_1 > 1.3:
                f1_inter_match = True

            if f1_inter_match:
                f1_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f1_inter_FP.add(sorted_peaks[pos + 1])  # n1

            # 特征2的interFP规则检查
            f2_inter_match = False

            # 规则1: p1 n1>0.3
            if prev1_2 > 0.3 and next1_2 > 0.3:
                f2_inter_match = True

            # 规则2: p2 n2>0.3
            elif prev2_2 > 0.3 and next2_2 > 0.3:
                f2_inter_match = True

            if f2_inter_match:
                f2_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f2_inter_FP.add(sorted_peaks[pos + 1])  # n1

            # 特征4的interFP规则检查
            f4_inter_match = False

            # 规则1: 0<n1 n2<0.39
            if 0 < next1_4 < 0.39 and 0 < next2_4 < 0.39:
                f4_inter_match = True

            # 规则2: p1>n1>n2,p1>c>n2,n2<0.39
            elif (prev1_4 > next1_4 > next2_4 and prev1_4 > current4 > next2_4 and next2_4 < 0.39):
                f4_inter_match = True

            # 规则3: c>0,n1 p1>0.6,n2<0.39
            elif (current4 > 0 and next1_4 > 0.6 and prev1_4 > 0.6 and next2_4 < 0.39):
                f4_inter_match = True

            # 规则4: 0<c<0.2
            elif 0 < current4 < 0.2:
                f4_inter_match = True
                f4_inter_FP.add(sorted_peaks[pos])
                f4_inter_FP.add(sorted_peaks[pos + 2])

            # 规则5: c<0, n1>0
            elif current4 < 0 and next1_4 > 0:
                f4_inter_match = True

            # 规则6: p1-c>=1
            elif prev1_4 - current4 >= 1:
                f4_inter_match = True

            # 规则7: c>0,n1 n2<0
            elif current4 > 0 and next1_4 < 0 and next2_4 < 0.1:
                f4_inter_match = True

            # 规则8: c<0, n1 n2<0
            elif current4 < 0 and next1_4 < 0 and next2_4 < 0:
                f4_inter_match = True

            if f4_inter_match:
                f4_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f4_inter_FP.add(sorted_peaks[pos + 1])  # n1

            # 特征5的interFP规则检查
            # f5:p2 p1 c < 0.72
            if prev2_5 <= 0.8 and prev1_5 <= 0.72 and current5 <= 0.72:
                f5_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f5_inter_FP.add(sorted_peaks[pos + 1])  # n1
            if prev1_5 <= 0.6 and current5 <= 0.6 and next1_5 <= 0.7:
                f5_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f5_inter_FP.add(sorted_peaks[pos + 1])  # n1

            # 特征6的interFP规则检查
            # f6:p1 c n1 < 0.72
            if prev1_6 <= 0.8 and current6 <= 0.72 and next1_6 <= 0.72:
                f6_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f6_inter_FP.add(sorted_peaks[pos + 1])  # n1
            if current6 <= 0.6 and next1_6 <= 0.6 and next2_6 <= 0.7:
                f6_inter_FP.add(sorted_peaks[pos - 1])  # p1
                f6_inter_FP.add(sorted_peaks[pos + 1])  # n1

        # 将interFP检测结果合并到对应的特征误报集合中
        f1_warning_FP.update(f1_inter_FP)
        f2_warning_FP.update(f2_inter_FP)
        f4_warning_FP.update(f4_inter_FP)
        f5_warning_FP.update(f5_inter_FP)
        f5_warning_FP.update(f6_inter_FP)  # 特征6的结果也加入特征5误报集合

        # 计算最终的误报集合（所有特征集合的交集）
        false_positive_absolute = f1_warning_FP & f2_warning_FP & f4_warning_FP & f5_warning_FP

        # 特征3判断：当存在两个相邻误报点且距离小于0.2*中位数时
        if len(false_positive_absolute) >= 2:
            # 计算峰值间隔的中位数
            peak_intervals = []
            for i in range(len(sorted_peaks) - 1):
                interval = sorted_peaks[i + 1] - sorted_peaks[i]
                peak_intervals.append(interval)
            median_interval = np.median(peak_intervals) if peak_intervals else 100

            fp_list = sorted(false_positive_absolute)
            refined_fp = self.apply_feature3_judgment(fp_list, median_interval, sorted_peaks, peak_to_position)
            false_positive_absolute = set(refined_fp)

        # 保存结果
        self.false_positive_peaks = sorted(false_positive_absolute)

        return True

    def analyze_peaks_for_missed(self):
        """
        专门用于漏检分析的方法，基于有效峰值（排除已标记为假的点）重新计算特征值进行分析
        """
        if not self.signal_learner.current_peaks or len(self.signal_learner.current_peaks) < 3:
            return False

        # 清空之前的结果
        self.missed_peaks = []

        # 获取有效峰值（未标记为假的点）
        valid_peaks = [peak for peak in self.signal_learner.current_peaks
                      if peak not in self.signal_learner.marked_peaks or self.signal_learner.marked_peaks[peak]]

        if len(valid_peaks) < 3:
            return False

        valid_peaks = sorted(valid_peaks)

        # 重新计算有效峰值的特征
        # 临时保存当前状态
        original_peaks = self.signal_learner.current_peaks.copy()
        original_marked = self.signal_learner.marked_peaks.copy()

        # 临时设置为只包含有效峰值
        self.signal_learner.current_peaks = valid_peaks
        self.signal_learner.marked_peaks = {peak: True for peak in valid_peaks}

        # 重新计算特征值
        self.signal_learner.calculate_peak_features()

        # 获取重新计算的特征
        features = {}
        for peak in valid_peaks:
            if peak in self.signal_learner.peak_features:
                # 确保特征是数值类型
                peak_features = []
                for f in self.signal_learner.peak_features[peak]:
                    try:
                        if f == "NA":
                            peak_features.append(0.0)  # 将NA转换为0
                        else:
                            peak_features.append(float(f))
                    except (ValueError, TypeError):
                        peak_features.append(0.0)

                # 确保特征列表长度为6
                while len(peak_features) < 6:
                    peak_features.append(0.0)

                features[peak] = peak_features

        # 恢复原始状态
        self.signal_learner.current_peaks = original_peaks
        self.signal_learner.marked_peaks = original_marked

        if not features:
            print("没有有效的特征数据，无法进行漏检分析")
            return False

        # 对有效峰值按位置排序
        sorted_peaks = sorted(features.keys())
        peak_to_position = {peak: i for i, peak in enumerate(sorted_peaks)}
        max_position = len(sorted_peaks) - 1
        
        # 初始化各特征的漏检集合
        f1_warning_miss = set()
        f2_warning_miss = set()
        f4_warning_miss = set()
        f5_warning_miss = set()
        
        # 处理特征1：相邻时间差的局部相对偏差
        for peak in sorted_peaks:
            pos = peak_to_position[peak]
            if pos < 1 or pos >= max_position - 1:
                continue  # 没有足够的前后索引
                
            current = features[peak][0]  # 特征1
            prev1 = features[sorted_peaks[pos-1]][0] if pos > 0 else 0
            next1 = features[sorted_peaks[pos+1]][0] if pos < max_position else 0
            next2 = features[sorted_peaks[pos+2]][0] if pos+2 <= max_position else 0
            
            # 漏检检测规则
            if current > 0.35:
                if next1 > 0.35 and next2 < 0.35:
                    f1_warning_miss.add(peak)
                elif current + prev1 + next1 > 1.0:
                    # 尝试找到前一个点
                    if pos > 0:
                        f1_warning_miss.add(sorted_peaks[pos-1])
        
        # 处理特征2：滑动窗口内的时间差变异系数
        for peak in sorted_peaks:
            pos = peak_to_position[peak]
            if pos < 2 or pos > max_position - 3:
                continue  # 没有足够的前后索引
                
            current = features[peak][1]  # 特征2
            
            # 漏检检查
            if current > 0.2:
                # 获取后续点的特征
                next_features = []
                for offset in range(1, min(5, max_position-pos+1)):
                    next_features.append(features[sorted_peaks[pos+offset]][1])
                
                if len(next_features) >= 3 and all(f > 0.15 for f in next_features[:3]):
                    if pos+1 <= max_position:
                        f2_warning_miss.add(sorted_peaks[pos+1])
        
        # 处理特征4：时间差趋势的局部一致性
        for peak in sorted_peaks:
            pos = peak_to_position[peak]
            if pos < 1 or pos >= max_position:
                continue  # 没有足够的前后索引
                
            current = features[peak][3]  # 特征4
            
            # 漏检检查
            if current > -1 and current < 0.35:
                f4_warning_miss.add(peak)
        
        # 处理特征5和6：峰间信号长度的全局相对比
        for peak in sorted_peaks:
            pos = peak_to_position[peak]
            if pos < 1 or pos >= max_position:
                continue  # 没有足够的前后索引

            try:
                current5 = float(features[peak][4])  # 特征5
                current6 = float(features[peak][5])  # 特征6
                sum_56 = current5 + current6

                # 漏检检查
                if current5 > 1.5:
                    f5_warning_miss.add(peak)

                if current5 > 2.0:
                    is_local_max = True
                    for offset in [-1, 1]:
                        neighbor_pos = pos + offset
                        if 0 <= neighbor_pos <= max_position:
                            neighbor_peak = sorted_peaks[neighbor_pos]
                            neighbor_sum = float(features[neighbor_peak][4]) + float(features[neighbor_peak][5])
                            if sum_56 <= neighbor_sum:
                                is_local_max = False
                                break
                    if is_local_max:
                        f5_warning_miss.add(peak)
            except (ValueError, TypeError):
                pass
        
        # 计算最终的漏检集合（所有特征集合的交集）
        miss_absolute = f1_warning_miss & f2_warning_miss & f4_warning_miss & f5_warning_miss

        # 保存结果
        self.missed_peaks = sorted(miss_absolute)

        return True

    def find_next_valid_peak(self, peak):
        """
        找到指定峰值之后的下一个有效峰值
        """
        all_peaks = sorted(self.signal_learner.current_peaks)
        try:
            peak_index = all_peaks.index(peak)
            for i in range(peak_index + 1, len(all_peaks)):
                next_peak = all_peaks[i]
                if next_peak not in self.signal_learner.marked_peaks or self.signal_learner.marked_peaks[next_peak]:
                    return next_peak
        except ValueError:
            pass
        return None

    def calculate_feature3(self, heights):
        """
        计算特征3：高度波动的局部相对偏差

        参数:
        heights: 三个峰的高度列表 [prev_height, current_height, next_height]

        返回:
        特征3的值
        """
        if len(heights) != 3:
            return 0.0

        prev_height, current_height, next_height = heights

        if prev_height == 0 or next_height == 0:
            return 0.0

        # 计算相对偏差
        rel_diff_prev = abs(current_height - prev_height) / prev_height
        rel_diff_next = abs(current_height - next_height) / next_height

        return (rel_diff_prev + rel_diff_next) / 2

    def apply_feature3_judgment(self, fp_list, median_interval, sorted_peaks, peak_to_position):
        """
        应用特征3判断来精化误报检测结果
        """
        refined_fp = []
        i = 0

        while i < len(fp_list):
            current_fp = fp_list[i]

            # 检查是否有相邻的误报点
            if i + 1 < len(fp_list):
                next_fp = fp_list[i + 1]
                distance = next_fp - current_fp

                # 如果两个误报点距离小于0.2*中位数，启用特征3判断
                if distance < 0.2 * median_interval:
                    # 获取三个峰的位置和高度
                    pos1 = peak_to_position[current_fp]
                    pos2 = peak_to_position[next_fp]

                    # 获取前一个和后一个真实峰
                    prev_peak = None
                    next_peak = None

                    if pos1 > 0:
                        prev_peak = sorted_peaks[pos1 - 1]
                    if pos2 < len(sorted_peaks) - 1:
                        next_peak = sorted_peaks[pos2 + 1]

                    if prev_peak is not None and next_peak is not None:
                        # 获取高度信息
                        prev_height = self.signal[prev_peak] if prev_peak < len(self.signal) else 0
                        current_height1 = self.signal[current_fp] if current_fp < len(self.signal) else 0
                        current_height2 = self.signal[next_fp] if next_fp < len(self.signal) else 0
                        next_height = self.signal[next_peak] if next_peak < len(self.signal) else 0

                        # 计算两种情况下的特征3
                        # 情况1：current_fp是真实峰
                        heights1 = [prev_height, current_height1, next_height]
                        feature3_1 = self.calculate_feature3(heights1)

                        # 情况2：next_fp是真实峰
                        heights2 = [prev_height, current_height2, next_height]
                        feature3_2 = self.calculate_feature3(heights2)

                        # 较小的特征3值对应真实峰，较大的对应误报
                        if feature3_1 < feature3_2:
                            refined_fp.append(next_fp)  # next_fp是误报
                        else:
                            refined_fp.append(current_fp)  # current_fp是误报
                    else:
                        # 无法获取足够的邻近峰，保留两个误报点
                        refined_fp.extend([current_fp, next_fp])

                    i += 2  # 跳过下一个点，因为已经处理了
                else:
                    # 距离大于0.2*中位数，直接通过
                    refined_fp.append(current_fp)
                    i += 1
            else:
                # 最后一个点，直接添加
                refined_fp.append(current_fp)
                i += 1

        return refined_fp

    def mark_false_positives(self):
        """
        将识别出的误报峰值标记为错误
        """
        if not self.false_positive_peaks:
            return 0
        
        count = 0
        for peak in self.false_positive_peaks:
            if peak in self.signal_learner.current_peaks and peak in self.signal_learner.marked_peaks:
                if self.signal_learner.marked_peaks[peak]:  # 只修改当前标记为正确的峰值
                    self.signal_learner.marked_peaks[peak] = False
                    count += 1
        return count
    
    def find_missed_peaks(self, missed_intervals=None):
        """
        在分析器识别出的漏检区间(A-B)中寻找漏检的峰值
        使用局部极大值检测而非find_peaks函数，更可靠地找出漏检点
        
        参数:
        missed_intervals: 漏检区间列表，格式为[(A1, B1), (A2, B2), ...]，其中A是漏检位置，B是下一个有效峰值
        """
        if self.signal is None or len(self.signal) == 0:
            return 0

        # 使用所有峰值进行初步检查
        all_peaks = sorted(self.signal_learner.current_peaks)

        if len(all_peaks) < 2:
            return 0
        
        # 计算峰值间隔的中位数
        peak_intervals = np.diff(all_peaks)
        median_interval = np.median(peak_intervals)

        # 清空已添加的漏检峰值列表
        self.added_missed_peaks = []
        count = 0

        # 如果没有提供漏检区间，则返回0
        if not missed_intervals or len(missed_intervals) == 0:
            return 0
        
        # 处理每个漏检区间
        for a_peak, b_peak in missed_intervals:
            interval = b_peak - a_peak
            
            # 根据间隔计算应该有几个漏检峰值
            num_missing = round(interval / median_interval) - 1
            if num_missing < 1:
                continue
                

            
            # 在A-B之间查找所有局部极大值
            # 局部极大值的定义：比左右两侧窗口内的所有点都高
            window_size = 5  # 局部极大值窗口大小
            
            # 获取A-B之间的信号
            start_idx = a_peak + 1
            end_idx = b_peak
            if end_idx <= start_idx:
                continue
            
            # 在A-B之间查找所有局部极大值
            local_maxima = []
            signal_length = len(self.signal)

            # 确保搜索范围不超出信号边界
            search_start = max(start_idx + window_size, 0)
            search_end = min(end_idx - window_size, signal_length)

            for i in range(search_start, search_end):
                # 确保索引不超出边界
                if i - window_size < 0 or i + window_size >= signal_length:
                    continue

                # 检查是否为局部极大值
                is_local_max = True
                for j in range(1, window_size + 1):
                    if (self.signal[i] <= self.signal[i - j] or
                        self.signal[i] <= self.signal[i + j]):
                        is_local_max = False
                        break

                if is_local_max:
                    local_maxima.append((i, self.signal[i]))  # 记录位置和高度
            
            # 如果找到的局部极大值数量少于需要的漏检点数量，可以考虑放宽条件
            if len(local_maxima) < num_missing:
                # 放宽局部极大值的定义：只需比左右相邻的点高
                local_maxima = []

                # 确保搜索范围不超出信号边界
                relaxed_start = max(start_idx + 1, 1)
                relaxed_end = min(end_idx - 1, signal_length - 1)

                for i in range(relaxed_start, relaxed_end):
                    # 确保索引不超出边界
                    if i - 1 < 0 or i + 1 >= signal_length:
                        continue

                    if self.signal[i] > self.signal[i - 1] and self.signal[i] > self.signal[i + 1]:
                        local_maxima.append((i, self.signal[i]))

            # 如果仍然没有找到足够的局部极大值
            if len(local_maxima) < num_missing:
                # 可以继续放宽条件，或者按等距原则添加点
                # 这里我们选择按等距原则添加点
                if len(local_maxima) == 0:
                    for j in range(1, num_missing + 1):
                        # 计算等距位置
                        pos = int(a_peak + j * (interval / (num_missing + 1)))
                        # 确保位置在信号范围内
                        if 0 <= pos < signal_length:
                            local_maxima.append((pos, self.signal[pos]))

                    print(f"使用等距原则添加了{len(local_maxima)}个点")
            
            # 根据需要的漏检点数量选择最合适的局部极大值
            selected_peaks = []
            
            if num_missing == 1:
                # 如果只需要一个漏检点，选择最接近中间的那个
                mid_point = (a_peak + b_peak) / 2
                
                # 获取A和B处的高度平均值
                a_height = self.signal[a_peak] if 0 <= a_peak < signal_length else 0
                b_height = self.signal[b_peak] if 0 <= b_peak < signal_length else 0
                avg_height = (a_height + b_height) / 2
                
                # 如果有多个候选点距离中点相同，选择高度最接近A、B平均高度的点
                min_distance = float('inf')
                best_peak = None
                
                for peak, height in local_maxima:
                    distance = abs(peak - mid_point)
                    
                    # 如果找到更近的点，直接更新
                    if distance < min_distance:
                        min_distance = distance
                        best_peak = peak
                    # 如果距离相同，比较高度接近度
                    elif abs(distance - min_distance) < 1e-6:  # 浮点数比较
                        current_height_diff = abs(height - avg_height)
                        best_height = self.signal[best_peak] if 0 <= best_peak < signal_length else 0
                        best_height_diff = abs(best_height - avg_height)

                        # 如果当前点的高度更接近平均高度，更新选择
                        if current_height_diff < best_height_diff:
                            best_peak = peak

                if best_peak is not None:
                    best_height = self.signal[best_peak] if 0 <= best_peak < signal_length else 0
                    print(f"选择索引{best_peak}作为漏检点，距中点{mid_point:.1f}的距离为{abs(best_peak - mid_point):.1f}，高度为{int(best_height)}，A-B平均高度为{int(avg_height)}")
                    selected_peaks.append(best_peak)
                else:
                    print("未找到合适的漏检点")
            else:
                # 如果需要多个漏检点，将区间等分，选择最接近每个等分点的局部极大值
                # 获取A和B处的高度平均值
                a_height = self.signal[a_peak] if 0 <= a_peak < signal_length else 0
                b_height = self.signal[b_peak] if 0 <= b_peak < signal_length else 0
                avg_height = (a_height + b_height) / 2
                
                # 对每个等分点，选择最合适的局部极大值
                for j in range(1, num_missing + 1):
                    ideal_pos = a_peak + j * (interval / (num_missing + 1))
                    
                    # 如果有多个候选点距离等分点相同，选择高度最接近A、B平均高度的点
                    min_distance = float('inf')
                    best_peak = None
                    
                    for peak, height in local_maxima:
                        distance = abs(peak - ideal_pos)
                        
                        # 如果找到更近的点，直接更新
                        if distance < min_distance:
                            min_distance = distance
                            best_peak = peak
                        # 如果距离相同，比较高度接近度
                        elif abs(distance - min_distance) < 1e-6:  # 浮点数比较
                            current_height_diff = abs(height - avg_height)
                            best_height = self.signal[best_peak] if 0 <= best_peak < signal_length else 0
                            best_height_diff = abs(best_height - avg_height)

                            # 如果当前点的高度更接近平均高度，更新选择
                            if current_height_diff < best_height_diff:
                                best_peak = peak

                    if best_peak is not None:
                        best_height = self.signal[best_peak] if 0 <= best_peak < signal_length else 0
                        print(f"选择索引{best_peak}作为漏检点，距等分点{ideal_pos:.1f}的距离为{abs(best_peak - ideal_pos):.1f}，高度为{int(best_height)}，A-B平均高度为{int(avg_height)}")
                        selected_peaks.append(best_peak)
                        # 从local_maxima中移除这个峰值，避免重复选择
                        local_maxima = [lm for lm in local_maxima if lm[0] != best_peak]
                        if not local_maxima:  # 如果没有更多的局部极大值了
                            break
            
            # 添加选中的漏检峰值
            for peak_idx in selected_peaks:
                # 检查是否已经在当前峰值列表中
                if peak_idx not in self.signal_learner.current_peaks:
                    # 添加到当前峰值列表
                    self.signal_learner.current_peaks.append(peak_idx)
                    self.signal_learner.current_peaks.sort()
                    
                    # 标记为漏检找回的正确样本（标记为2）
                    self.signal_learner.marked_peaks[peak_idx] = 2
                    # 记录为新增加的点
                    self.signal_learner.newly_added_peaks.add(peak_idx)
                    
                    # 记录峰值高度
                    if 0 <= peak_idx < len(self.signal):
                        self.signal_learner.peak_heights[peak_idx] = self.signal[peak_idx]
                        peak_height = self.signal[peak_idx]
                    else:
                        self.signal_learner.peak_heights[peak_idx] = 0
                        peak_height = 0

                    # 添加到已添加的漏检峰值列表
                    self.added_missed_peaks.append(peak_idx)

                    count += 1
                    print(f"在位置{peak_idx}添加了漏检的峰值点，高度为{int(peak_height)}")
                
                # 如果点已存在但被标记为假，重新标记为漏检找回的正确样本（标记为2，显示为五角星）
                elif peak_idx in self.signal_learner.marked_peaks and not self.signal_learner.marked_peaks[peak_idx]:
                    # 重新标记为漏检找回的正确样本（标记为2）
                    self.signal_learner.marked_peaks[peak_idx] = 2
                    # 记录为新增加的点
                    self.signal_learner.newly_added_peaks.add(peak_idx)
                    # 添加到已添加的漏检峰值列表
                    self.added_missed_peaks.append(peak_idx)
                    count += 1
        
        if count > 0:
            print(f"共添加或重新标记了{count}个漏检峰值点")
        else:
            print("未找到需要添加的漏检峰值点")
            
        return count
    
    def apply_corrections(self, update_plot=True):
        """
        智能峰值检测与修正Pipeline

        执行流程：
        1. 初始化 -> 保存初始状态
        2. 循环执行：
           a) 误报检测 -> 标记误报 -> 重新计算特征
           b) 漏检检测 -> 估计漏检区间 -> 找补漏检峰值 -> 重新计算特征
        3. 终止条件：连续两轮误报无更新 且 连续两轮漏检无更新
        4. 最终处理 -> 保存结果 -> 更新显示
        """
        # === 1. 初始化阶段 ===
        total_changes = 0
        base_name = os.path.splitext(self.signal_learner.current_filename)[0]
        output_folder = self.signal_learner.file_manager.output_folder

        # 保存初始状态
        self._save_initial_state(base_name, output_folder)

        # === 2. 循环检测阶段 ===
        fp_no_change_count = 0  # 连续无误报更新的次数
        miss_no_change_count = 0  # 连续无漏检更新的次数
        round_number = 0

        while True:
            round_number += 1

            # === 2a. 误报检测与处理 ===
            fp_changes = self._process_false_positives(round_number)
            if fp_changes is None:  # 检测失败
                break
            elif fp_changes > 0:
                fp_no_change_count = 0
                total_changes += fp_changes
                self._recalculate_features("误报处理后")
            else:
                fp_no_change_count += 1

            # === 2b. 漏检检测与处理 ===
            miss_changes = self._process_missed_peaks(round_number)
            if miss_changes is None:  # 检测失败
                miss_no_change_count += 1
            elif miss_changes > 0:
                miss_no_change_count = 0
                total_changes += miss_changes
                self._recalculate_features("漏检处理后")
            else:
                miss_no_change_count += 1

            # === 2c. 检查终止条件 ===
            if self._should_terminate(fp_no_change_count, miss_no_change_count, round_number):
                break

        # === 3. 最终处理阶段 ===
        return self._finalize_results(total_changes, base_name, output_folder, update_plot)

    def _save_initial_state(self, base_name, output_folder):
        """保存初始峰值状态"""
        init_file_path = os.path.join(output_folder, f"{base_name}-init.txt")
        if not os.path.exists(init_file_path):
            self.signal_learner.save_peaks_with_features(target_file=init_file_path)

    def _process_false_positives(self, round_number):
        """处理误报检测"""

        # 执行误报检测
        if not self.analyze_peaks_for_fp():
            return None

        # 处理检测结果
        fp_changes = self.mark_false_positives()

        return fp_changes

    def _process_missed_peaks(self, round_number):
        """处理漏检检测与找补"""

        # 执行漏检检测
        if not self.analyze_peaks_for_missed():
            return None

        if not self.missed_peaks:
            return 0

        # 获取漏检区间
        missed_intervals = self._get_missed_intervals()

        if not missed_intervals:
            return 0

        # 执行漏检找补
        miss_changes = self.find_missed_peaks(missed_intervals)

        return miss_changes

    def _get_missed_intervals(self):
        """获取漏检区间"""
        valid_peaks = [peak for peak in self.signal_learner.current_peaks
                      if peak not in self.signal_learner.marked_peaks or self.signal_learner.marked_peaks[peak]]
        valid_peaks.sort()

        missed_intervals = []
        for miss_pos in self.missed_peaks:
            next_valid_peak = None
            for peak in valid_peaks:
                if peak > miss_pos:
                    next_valid_peak = peak
                    break
            if next_valid_peak:
                missed_intervals.append((miss_pos, next_valid_peak))

        return missed_intervals

    def _recalculate_features(self, context):
        """重新计算特征值"""
        self.signal_learner.calculate_peak_features()

    def _should_terminate(self, fp_no_change_count, miss_no_change_count, round_number):
        """检查是否应该终止循环"""

        if fp_no_change_count >= 2 and miss_no_change_count >= 2:
            return True

        if round_number >= 20:
            return True

        return False

    def _finalize_results(self, total_changes, base_name, output_folder, update_plot):
        """最终处理结果"""

        if total_changes > 0:
            self.signal_learner.calculate_peak_features()

            # 保存最终结果
            final_file_path = os.path.join(output_folder, f"{base_name}-J.txt")
            self.signal_learner.save_peaks_with_features(target_file=final_file_path)

            # 更新图表（只在最后更新一次）
            if update_plot:
                print("更新显示图表")
                self.signal_learner.update_plot()
                return True

        return total_changes > 0

class FeatureCalculator:
    """
    特征计算器，用于计算峰值的特征向量
    """
    def __init__(self):
        """初始化特征计算器"""
        pass
    
    def calculate_peak_features(self, signal, peaks, peak_heights=None, marked_peaks=None):
        """
        计算所有峰值的特征
        
        参数:
        signal: 信号数据
        peaks: 峰值列表
        peak_heights: 峰值高度字典（可选）
        marked_peaks: 标记状态字典（可选），用于跳过已标记为假的点
        
        返回:
        dict: 峰值特征字典，键为峰值索引，值为特征向量
        """
        if not peaks or len(peaks) < 2:
            print("峰值数量不足，无法计算特征")
            return {}
            
        # 初始化特征字典
        peak_features = {}
        
        try:
            # 获取所有有效峰值（跳过已标记为假的点）
            if marked_peaks:
                valid_peaks = [peak for peak in peaks if peak not in marked_peaks or marked_peaks[peak]]
            else:
                valid_peaks = peaks.copy()
                
            valid_peaks = sorted(valid_peaks)
            
            # 所有峰值，包括标记为假的点，用于计算特征
            all_peaks = sorted(peaks)
            
            if len(valid_peaks) < 2:
                print("有效峰值数量不足，无法计算特征")
                return {}
                
            # 计算相邻峰之间的时间间隔（只考虑有效峰值）
            peak_intervals = np.diff(valid_peaks)
            
            # 计算峰值高度
            heights = {}
            for peak in all_peaks:
                if peak < len(signal):
                    heights[peak] = signal[peak]
                elif peak_heights and peak in peak_heights:
                    heights[peak] = peak_heights[peak]
                else:
                    heights[peak] = 0
            
            # 提取所有峰值高度到列表
            peak_heights_list = [heights.get(peak, 0) for peak in valid_peaks]
            
            # 计算峰间信号长度的全局中位数（用于特征5和6）
            median_interval = np.median(peak_intervals)
            
            # 创建峰值位置映射，用于快速查找前后有效峰值
            valid_peak_positions = {peak: i for i, peak in enumerate(valid_peaks)}
            
            # 为每个峰值计算特征（包括所有峰值，但计算时只考虑有效峰值）
            for peak in all_peaks:
                # 初始化特征向量 - 现在有6个特征
                features = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
                
                # 找出当前峰值在有效峰值列表中的位置
                if peak in valid_peak_positions:
                    # 如果是有效峰值，正常计算特征
                    i = valid_peak_positions[peak]
                    
                    # 特征1：相邻时间差的局部相对偏差
                    if len(valid_peaks) >= 3:  # 至少需要3个峰值
                        if i == 0:  # 第一个峰
                            if len(valid_peaks) >= 3:  # 需要至少3个峰
                                d_next = valid_peaks[1] - valid_peaks[0]
                                d_next2 = valid_peaks[2] - valid_peaks[1]
                                d_mean = (d_next + d_next2) / 2
                                if d_mean > 0:
                                    features[0] = round(abs(d_next - d_next2) / d_mean, 2)
                        elif i == len(valid_peaks) - 1:  # 最后一个峰
                            if len(valid_peaks) >= 3:  # 需要至少3个峰
                                d_prev = valid_peaks[-1] - valid_peaks[-2]
                                d_prev2 = valid_peaks[-2] - valid_peaks[-3]
                                d_mean = (d_prev + d_prev2) / 2
                                if d_mean > 0:
                                    features[0] = round(abs(d_prev - d_prev2) / d_mean, 2)
                        else:  # 中间峰
                            d_prev = valid_peaks[i] - valid_peaks[i-1]
                            d_next = valid_peaks[i+1] - valid_peaks[i]
                            d_mean = (d_prev + d_next) / 2
                            if d_mean > 0:
                                features[0] = round(abs(d_prev - d_next) / d_mean, 2)
                    
                    # 特征2：滑动窗口内的时间差变异系数
                    if len(valid_peaks) >= 4:  # 至少需要4个峰值才能计算3个时间差
                        if i <= 1:  # 前2个峰
                            # 取后续3个峰组成窗口
                            end_idx = min(i + 4, len(valid_peaks))
                            window_peaks = valid_peaks[:end_idx]
                            if len(window_peaks) >= 4:
                                window_intervals = np.diff(window_peaks)
                                if len(window_intervals) >= 3 and np.mean(window_intervals) > 0:
                                    cv = np.std(window_intervals) / np.mean(window_intervals)
                                    features[1] = round(cv, 2)
                        elif i >= len(valid_peaks) - 2:  # 后2个峰
                            # 取前序3个峰组成窗口
                            start_idx = max(0, i - 3)
                            window_peaks = valid_peaks[start_idx:]
                            if len(window_peaks) >= 4:
                                window_intervals = np.diff(window_peaks)
                                if len(window_intervals) >= 3 and np.mean(window_intervals) > 0:
                                    cv = np.std(window_intervals) / np.mean(window_intervals)
                                    features[1] = round(cv, 2)
                        else:  # 中间峰
                            # 以当前峰为中心，取前后各2个峰
                            start_idx = max(0, i - 2)
                            end_idx = min(i + 3, len(valid_peaks))
                            window_peaks = valid_peaks[start_idx:end_idx]
                            if len(window_peaks) >= 5:
                                window_intervals = np.diff(window_peaks)
                                if len(window_intervals) >= 4 and np.mean(window_intervals) > 0:
                                    cv = np.std(window_intervals) / np.mean(window_intervals)
                                    features[1] = round(cv, 2)
                    
                    # 特征3：高度波动的局部相对偏差
                    if len(peak_heights_list) >= 2:
                        if i == 0:  # 第一个峰
                            if peak_heights_list[1] != 0:
                                rel_diff = abs(peak_heights_list[0] - peak_heights_list[1]) / peak_heights_list[1]
                                features[2] = round(rel_diff, 2)
                        elif i == len(peak_heights_list) - 1:  # 最后一个峰
                            if peak_heights_list[-2] != 0:
                                rel_diff = abs(peak_heights_list[-1] - peak_heights_list[-2]) / peak_heights_list[-2]
                                features[2] = round(rel_diff, 2)
                        else:  # 中间峰
                            rel_diff_prev = 0
                            rel_diff_next = 0
                            if peak_heights_list[i-1] != 0:
                                rel_diff_prev = abs(peak_heights_list[i] - peak_heights_list[i-1]) / peak_heights_list[i-1]
                            if peak_heights_list[i+1] != 0:
                                rel_diff_next = abs(peak_heights_list[i] - peak_heights_list[i+1]) / peak_heights_list[i+1]
                            features[2] = round((rel_diff_prev + rel_diff_next) / 2, 2)
                    
                    # 特征4：时间差趋势的局部一致性
                    if len(peak_intervals) >= 2:
                        if i == 0:  # 第一个峰
                            if len(peak_intervals) >= 2 and peak_intervals[0] > 0:
                                trend_next = (peak_intervals[1] - peak_intervals[0]) / peak_intervals[0]
                                features[3] = round(1 - abs(trend_next), 2)
                        elif i == len(valid_peaks) - 1:  # 最后一个峰
                            if len(peak_intervals) >= 2 and peak_intervals[-2] > 0:
                                trend_prev = (peak_intervals[-1] - peak_intervals[-2]) / peak_intervals[-2]
                                features[3] = round(1 - abs(trend_prev), 2)
                        elif i < len(peak_intervals):  # 中间峰（非最后一个）
                            if i > 0 and peak_intervals[i-1] > 0 and peak_intervals[i] > 0:
                                trend_prev = (peak_intervals[i] - peak_intervals[i-1]) / peak_intervals[i-1]
                                trend_next = (peak_intervals[i+1] - peak_intervals[i]) / peak_intervals[i] if i+1 < len(peak_intervals) else 0
                                features[3] = round(1 - abs(trend_prev - trend_next), 2)
                    
                    # 特征5：峰间信号长度的全局相对比（后）
                    if i < len(peak_intervals):  # 非最后一个峰
                        if median_interval > 0:
                            features[4] = round(peak_intervals[i] / median_interval, 2)
                    elif i > 0 and i-1 < len(peak_intervals):  # 最后一个峰，复用前一个峰的特征5
                        if median_interval > 0 and i-1 < len(peak_intervals):
                            features[4] = round(peak_intervals[i-1] / median_interval, 2)
                    
                    # 特征6：峰间信号长度的全局相对比（前）
                    if i > 0: # 非第一个峰
                        if i-1 < len(peak_intervals):  # 非第一个峰，使用前一个间隔
                            if median_interval > 0:
                                features[5] = round(peak_intervals[i-1] / median_interval, 2)
                    elif i == 0 and len(peak_intervals) > 0:  # 第一个峰，使用第一个间隔
                        if median_interval > 0:
                            features[5] = round(peak_intervals[0] / median_interval, 2)
                else:
                    # 被标记为假的峰值，无法直接计算特征，设置为NA
                    features = ["NA", "NA", "NA", "NA", "NA", "NA"]
                
                # 存储特征向量
                peak_features[peak] = features
            
        except Exception as e:
            print(f"计算特征时出错: {e}")
            import traceback
            traceback.print_exc()
        
        return peak_features

class FeatureExtractor:
    """
    特征提取器，基于IJK计算特征并输出为*-feature.txt格式
    功能3
    """

    def __init__(self, input_folder, output_folder):
        """
        初始化特征提取器

        参数:
        input_folder: 输入文件夹路径
        output_folder: 输出文件夹路径
        """
        self.input_folder = input_folder
        self.output_folder = output_folder
        self.files = []

        # 增益倍率字典（与post_prase.py保持一致）
        self.gain_multipliers = {
            1: 1.0,      # 旧倍率，新数据不再使用高增益
            2: 1.82,
            3: 2.46,
            4: 2.89,
            5: 3.72
        }

        # 创建输出文件夹
        os.makedirs(output_folder, exist_ok=True)

        # 加载文件列表
        self.load_file_list()

    def load_file_list(self):
        """加载文件列表"""
        import glob
        self.files = sorted(glob.glob(os.path.join(self.input_folder, "*.txt")))
        # 过滤掉已经生成的特征文件
        self.files = [f for f in self.files if not f.endswith('-feature.txt')]
        print(f"特征提取器找到 {len(self.files)} 个数据文件")

    def extract_ijk_features(self, signal_data, j_peaks):
        """
        基于IJK计算18个特征

        参数:
        signal_data: 信号数据
        j_peaks: J峰索引列表

        返回:
        features: 特征列表，每个元素包含18个特征值
        """
        features = []
        # 创建PeakDetector实例来使用find_adjacent_valleys方法
        # 为每个J峰找到对应的I和K点
        peak_detector = PeakDetector()
        ijk_points = []
        for j_idx in j_peaks:
            try:
                i_point, k_point = peak_detector.find_adjacent_valleys(
                    signal_data,
                    j_idx,
                    max_search_range=15,
                    min_distance=2,
                    min_amplitude_diff=0.7
                )

                if i_point is not None and k_point is not None:
                    ijk_points.append((j_idx, i_point, k_point))

            except Exception as e:
                print(f"处理J峰 {j_idx} 时出错: {e}")

        # 计算特征（需要至少两个周期才能计算J-J时间）
        for i in range(len(ijk_points) - 1):
            current_j, current_i, current_k = ijk_points[i]
            next_j = ijk_points[i + 1][0]  # 下一个周期的J点

            try:
                # 验证索引有效性
                if (current_j >= len(signal_data) or current_i >= len(signal_data) or
                    current_k >= len(signal_data) or next_j >= len(signal_data)):
                    print(f"索引超出范围，跳过特征计算: J={current_j}, I={current_i}, K={current_k}, next_J={next_j}, 信号长度={len(signal_data)}")
                    continue

                # 获取信号值并检查NaN
                j_val = signal_data[current_j]
                i_val = signal_data[current_i]
                k_val = signal_data[current_k]

                # 检查信号值是否为NaN或无穷大
                if (np.isnan(j_val) or np.isnan(i_val) or np.isnan(k_val) or
                    np.isinf(j_val) or np.isinf(i_val) or np.isinf(k_val)):
                    print(f"信号值包含NaN或无穷大，跳过特征计算: J={j_val}, I={i_val}, K={k_val}")
                    continue

                # 计算1个特征
                # 1. J绝对高度
                j_height = int(j_val)

                # 2. I绝对高度
                i_height = int(i_val)

                # 3. I-J幅值差
                ij_amplitude_diff = int(j_val - i_val)

                # 4. I-J斜率（添加除零检查）
                ij_slope_val = (j_val - i_val) / (current_j - current_i) * 100
                if np.isnan(ij_slope_val) or np.isinf(ij_slope_val):
                    print(f"I-J斜率计算结果为NaN/Inf，设为0: {ij_slope_val}")
                    ij_slope = 0
                else:
                    ij_slope = int(ij_slope_val)

                # 5. K绝对高度
                k_height = int(k_val)

                # 6. J-K幅值差
                jk_amplitude_diff = int(j_val - k_val)

                # 7. J-K斜率（添加除零检查）
                jk_slope_val = (k_val - j_val) / (current_k - current_j) * 100
                if np.isnan(jk_slope_val) or np.isinf(jk_slope_val):
                    print(f"J-K斜率计算结果为NaN/Inf，设为0: {jk_slope_val}")
                    jk_slope = 0
                else:
                    jk_slope = int(jk_slope_val)

                # 8. I-K幅值差
                ik_amplitude_diff = int(i_val - k_val)

                # 9. J-J时间（当前J到下一个J的时间，以采样点为单位）
                jj_time = int(next_j - current_j)

                # 新增的8个特征
                # 10. J峰尖锐度（二阶导数近似）
                j_sharpness = 0
                if current_j > 0 and current_j < len(signal_data) - 1:
                    second_derivative = signal_data[current_j-1] - 2*signal_data[current_j] + signal_data[current_j+1]
                    j_sharpness = int(abs(second_derivative) * 100)

                # 11. 波形面积（I-J-K三角形面积近似）
                # 使用梯形公式计算I到K之间的面积
                wave_area = 0
                if current_k > current_i:
                    for idx in range(current_i, current_k):
                        if idx + 1 < len(signal_data):
                            wave_area += (signal_data[idx] + signal_data[idx+1]) / 2
                wave_area = int(wave_area)

                # 12. J峰突出度（J峰与周围局部平均的比值）
                window_size = 5
                start_idx = max(0, current_j - window_size)
                end_idx = min(len(signal_data), current_j + window_size + 1)
                local_mean = np.mean(signal_data[start_idx:end_idx])
                if local_mean > 0:
                    j_prominence = int((j_val / local_mean) * 100)
                else:
                    j_prominence = 0

                # 将所有12个特征添加到列表
                current_features = [
                    j_height, i_height, ij_amplitude_diff, ij_slope,
                    k_height, jk_amplitude_diff, jk_slope, ik_amplitude_diff, jj_time,
                    j_sharpness, wave_area, j_prominence,
                ]

                features.append(current_features)

            except Exception as e:
                print(f"计算特征时出错，跳过此特征: {e}")
                print(f"  J={current_j}, I={current_i}, K={current_k}, next_J={next_j}")
                if current_j < len(signal_data):
                    print(f"  J值={signal_data[current_j]}")
                if current_i < len(signal_data):
                    print(f"  I值={signal_data[current_i]}")
                if current_k < len(signal_data):
                    print(f"  K值={signal_data[current_k]}")
                continue

        print(f"成功提取 {len(features)} 组特征，每组包含 16 个特征值")
        return features

    def extract_gain_from_filename(self, filename):
        """
        从文件名中提取gain等级

        参数:
        filename: 文件名

        返回:
        int: gain等级，如果无法提取则返回1（默认值）
        """
        import re

        # 支持多种格式
        # 格式1: gain5-125-74_1.txt
        match = re.search(r'gain(\d+)-', filename)
        if match:
            return int(match.group(1))

        # 格式2: gain_120_80.txt (假设没有gain数字表示gain1，应对有时候划取跨增益段落时候gainX的情况)
        if 'gain' in filename.lower() and not re.search(r'gain\d+', filename):
            return 1

        # 默认返回1（无gain缩放）
        return 1

    def restore_signal_from_gain(self, signal_data, gain_level):
        """
        根据gain等级还原信号的原始缩放

        参数:
        signal_data: 输入信号数据
        gain_level: gain等级

        返回:
        numpy.array: 还原后的信号数据
        """
        if gain_level not in self.gain_multipliers:
            print(f"警告：gain等级 {gain_level} 不在支持范围内，不进行缩放还原")
            return signal_data

        if gain_level == 1:
            # gain1不需要还原
            return signal_data

        multiplier = self.gain_multipliers[gain_level]
        print(f"检测到gain{gain_level}，使用倍率 {multiplier} 还原信号缩放")

        # 还原信号：除以gain倍率
        restored_signal = signal_data / multiplier

        return restored_signal

    def get_safe_output_path(self, original_path):
        """
        生成安全的输出文件路径，避免覆盖已存在的文件
        对于包含标签的文件名，序号会插入到标签之后

        参数:
        original_path: 原始文件路径

        返回:
        str: 安全的文件路径
        """
        if not os.path.exists(original_path):
            return original_path

        # 分离目录、文件名和扩展名
        dir_path = os.path.dirname(original_path)
        filename = os.path.basename(original_path)
        name_part, ext = os.path.splitext(filename)

        counter = 1

        # 循环查找可用的文件名
        while True:
            new_name = self._insert_counter_after_labels(name_part, counter)
            new_path = os.path.join(dir_path, f"{new_name}{ext}")

            if not os.path.exists(new_path):
                print(f"文件 {filename} 已存在，使用新文件名: {new_name}{ext}")
                return new_path
            counter += 1

            # 防止无限循环，最多尝试20次
            if counter > 20:
                print(f"警告：无法找到可用的文件名，将覆盖原文件: {original_path}")
                return original_path

    def _insert_counter_after_labels(self, name_part, counter):
        """
        在文件名的标签之后插入计数器

        例如：
        gain1-96-61-feature -> gain1-96-61_1-feature
        gain2-130-85-init -> gain2-130-85_1-init
        gain3-140-90-J -> gain3-140-90_1-J
        gain1-96-61_1-feature -> gain1-96-61_2-feature (已有序号的情况)
        """
        import re

        # 首先检查是否已经包含序号，如果有则移除旧序号
        # 匹配模式：gain数字-数字-数字_数字-后缀
        existing_counter_pattern = r'^(gain\d+-\d+-\d+)_\d+(-.*?)$'
        existing_match = re.match(existing_counter_pattern, name_part)

        if existing_match:
            # 如果已经有序号，移除旧序号，使用新序号
            prefix = existing_match.group(1)  # gain1-96-61
            suffix = existing_match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"

        # 匹配模式：gain数字-数字-数字-后缀（没有序号的情况）
        pattern = r'^(gain\d+-\d+-\d+)(-.*?)$'
        match = re.match(pattern, name_part)

        if match:
            # 如果匹配到标签格式，在标签后插入计数器
            prefix = match.group(1)  # gain1-96-61
            suffix = match.group(2)  # -feature, -init, -J等
            return f"{prefix}_{counter}{suffix}"
        else:
            # 如果不匹配标签格式，使用原来的方式
            return f"{name_part}_{counter}"

    def extract_labels_from_filename(self, filename):
        """
        从文件名中提取标签值

        参数:
        filename: 文件名

        返回:
        tuple: (label1, label2) 或 None
        """
        import re

        # 支持多种格式
        # 格式1: gain5-125-74_1.txt
        match = re.search(r'gain\d*-(\d+)-(\d+)(?:_\d+)?\.txt$', filename)
        if match:
            label1 = int(match.group(1))
            label2 = int(match.group(2))
            return label1, label2

        # 格式2: gain_120_80.txt
        match = re.search(r'gain_(\d+)_(\d+)\.txt$', filename)
        if match:
            label1 = int(match.group(1))
            label2 = int(match.group(2))
            return label1, label2

        # 格式3: selected_110_75.txt（旧格式）
        match = re.search(r'selected_(\d+)_(\d+)\.txt$', filename)
        if match:
            label1 = int(match.group(1))
            label2 = int(match.group(2))
            return label1, label2

        print(f"无法从文件名 '{filename}' 中提取标签")
        return None

    def process_single_file(self, filepath):
        """
        处理单个文件

        参数:
        filepath: 文件路径

        返回:
        bool: 处理是否成功
        """
        filename = os.path.basename(filepath)
        print(f"正在处理文件: {filename}")

        try:
            # 读取数据
            data = np.loadtxt(filepath)
            if len(data.shape) > 1:
                signal_data = data[:, 0]  # 使用第一列
            else:
                signal_data = data

            print(f"原始信号长度: {len(signal_data)}")

            # 第零步：根据文件名中的gain信息还原信号缩放
            gain_level = self.extract_gain_from_filename(filename)
            signal_data = self.restore_signal_from_gain(signal_data, gain_level)

            # 第一步：使用WaveFilter进行延拓、滤波、裁剪
            from signal_processor import WaveFilter
            wave_filter = WaveFilter(sampling_rate=64)

            # 镜像延拓信号
            extended_signal, extension_length = wave_filter.mirror_extend_signal(signal_data)
            if extended_signal is None:
                print("信号延拓失败，跳过此文件")
                return False

            # 应用带通滤波
            filtered_signal = wave_filter.apply_bandpass_filter(extended_signal)
            if filtered_signal is None:
                print("带通滤波失败，跳过此文件")
                return False

            # 移除延拓部分，获取滤波后的信号
            start_idx = extension_length
            end_idx = len(filtered_signal) - extension_length
            if start_idx >= end_idx:
                print("延拓长度过大，无法移除延拓部分，跳过此文件")
                return False

            filtered_trimmed_signal = filtered_signal[start_idx:end_idx]
            print(f"滤波后信号长度: {len(filtered_trimmed_signal)}")

            # 第二步：基于滤波后的信号进行J峰检测和优化
            temp_file_manager = FileManager(self.input_folder, self.output_folder)
            temp_optimizer = SignalPeakProcessor(temp_file_manager)

            # 使用滤波后的信号进行峰值检测
            temp_optimizer.signal1 = filtered_trimmed_signal
            temp_optimizer.current_filename = filename

            # 自动检测峰值
            temp_optimizer.auto_detect_peaks()

            # 运行FlawnessDiscriminator进行优化
            discriminator = FlawnessDiscriminator(temp_optimizer)
            discriminator.apply_corrections(update_plot=False)

            # 获取优化后的有效J峰（只使用标记为真的峰值）
            valid_peaks = [peak for peak in temp_optimizer.current_peaks
                          if peak not in temp_optimizer.marked_peaks or temp_optimizer.marked_peaks[peak]]
            final_j_indices = valid_peaks

            if len(final_j_indices) < 2:
                print(f"滤波后J峰数量不足 ({len(final_j_indices)}个)，跳过此文件")
                return False

            print(f"滤波后检测到有效J峰: {len(final_j_indices)} 个")

            # 第三步：使用滤波后的信号和J峰进行特征提取
            j_peaks = final_j_indices

            # 提取IJK特征（使用滤波后的信号）
            features = self.extract_ijk_features(filtered_trimmed_signal, j_peaks)

            if len(features) == 0:
                print("未提取到有效特征，跳过此文件")
                return False

            # 提取标签
            labels = self.extract_labels_from_filename(filename)
            if labels is None:
                print("无法提取标签，跳过此文件")
                return False

            label1, label2 = labels

            # 生成输出文件
            output_filename = filename.replace('.txt', '-feature.txt')
            output_path = os.path.join(self.output_folder, output_filename)

            # 确保输出文件夹存在
            os.makedirs(self.output_folder, exist_ok=True)

            # 防覆盖机制：如果文件已存在，生成新的文件名
            output_path = self.get_safe_output_path(output_path)

            # 写入特征文件
            with open(output_path, 'w') as f:
                for feature_row in features:
                    # 特征值以逗号分隔，最后两列是标签
                    feature_str = ','.join(map(str, feature_row))
                    line = f"{feature_str},{label1},{label2}\n"
                    f.write(line)

            print(f"特征文件已保存: {os.path.basename(output_path)}")
            print(f"包含 {len(features)} 行特征数据，每行16个特征")
            print(f"使用0.2-20Hz带通滤波，延拓长度: {wave_filter.extension_length}")
            return True

        except Exception as e:
            print(f"处理文件时出错: {e}")
            import traceback
            traceback.print_exc()
            return False

    def run(self):
        """运行特征提取"""

        if len(self.files) == 0:
            print("未找到任何数据文件")
            return

        print(f"找到 {len(self.files)} 个文件，开始处理...")

        success_count = 0
        for i, filepath in enumerate(self.files):
            print(f"\n处理进度: {i+1}/{len(self.files)}")
            if self.process_single_file(filepath):
                success_count += 1

        print(f"\n特征提取完成")
        print(f"成功处理: {success_count}/{len(self.files)} 个文件")
        print(f"特征文件保存在: {self.output_folder}")

class FeatureVisualizer:
    """
    特征可视化器，用于显示I-J-K特征点
    隶属于功能2
    """

    def __init__(self, input_folder, output_folder):
        """
        初始化特征可视化器

        参数:
        input_folder: 输入文件夹路径
        output_folder: 输出文件夹路径
        """
        self.input_folder = input_folder
        self.output_folder = output_folder

        # 文件管理
        self.files = []
        self.current_file_idx = 0
        self.current_filename = ""

        # 当前文件的数据
        self.signal_data = None
        self.j_peaks = []
        self.i_points = []  # I点列表
        self.k_points = []  # K点列表
        self.feature_points = []  # 存储(J, I, K)三元组

        # 图形界面
        self.fig = None
        self.ax = None

        # 加载文件列表
        self.load_file_list()

    def load_file_list(self):
        """加载文件列表"""
        import glob
        self.files = sorted(glob.glob(os.path.join(self.input_folder, "*.txt")))

    def load_current_file(self):
        """加载当前文件的数据，使用完整的J检优化流程"""
        if self.current_file_idx >= len(self.files):
            return False

        filepath = self.files[self.current_file_idx]
        self.current_filename = os.path.basename(filepath)

        try:
            # 创建临时的文件管理器和J优化器来获取数据
            temp_file_manager = FileManager(self.input_folder, self.output_folder)
            temp_optimizer = SignalPeakProcessor(temp_file_manager)

            if temp_optimizer.load_current_file(self.current_file_idx):
                # 运行FlawnessDiscriminator进行优化
                discriminator = FlawnessDiscriminator(temp_optimizer)
                discriminator.apply_corrections(update_plot=False)

                # 获取优化后的结果
                self.signal_data = temp_optimizer.signal1
                self.j_peaks = temp_optimizer.current_peaks

                # 只使用标记为真的峰值
                valid_peaks = [peak for peak in self.j_peaks
                              if peak not in temp_optimizer.marked_peaks or temp_optimizer.marked_peaks[peak]]
                self.j_peaks = valid_peaks

                return True
            else:
                print(f"无法加载文件: {self.current_filename}")
                return False

        except Exception as e:
            print(f"加载文件时出错: {e}")
            return False

    def _navigate_file(self, direction):
        """统一的文件导航方法"""
        if direction == 'next':
            if self.current_file_idx < len(self.files) - 1:
                self.current_file_idx += 1
                if self.load_current_file():
                    self.find_ik_points()
                    self.update_plot()
                    return True
            else:
                print("已经是最后一个文件")
        elif direction == 'prev':
            if self.current_file_idx > 0:
                self.current_file_idx -= 1
                if self.load_current_file():
                    self.find_ik_points()
                    self.update_plot()
                    return True
            else:
                print("已经是第一个文件")
        return False

    def next_file(self):
        """切换到下一个文件"""
        return self._navigate_file('next')

    def prev_file(self):
        """切换到上一个文件"""
        return self._navigate_file('prev')

    def find_ik_points(self):
        """为每个J峰找到对应的I和K点"""

        self.feature_points = []

        # 创建PeakDetector实例来使用find_adjacent_valleys方法
        peak_detector = PeakDetector()
        for j_idx in self.j_peaks:
            try:
                i_point, k_point = peak_detector.find_adjacent_valleys(
                    self.signal_data,
                    j_idx,
                    max_search_range=15,
                    min_distance=2,
                    min_amplitude_diff=0.7
                )

                if i_point is not None and k_point is not None:
                    self.feature_points.append((j_idx, i_point, k_point))

            except Exception as e:
                print(f"处理J峰 {j_idx} 时出错: {e}")

    def setup_plot(self):
        """设置绘图界面"""
        self.fig, self.ax = plt.subplots(1, 1, figsize=(16, 8))

        # 添加导航按钮
        ax_prev = plt.axes([0.02, 0.02, 0.08, 0.04])
        ax_next = plt.axes([0.12, 0.02, 0.08, 0.04])
        ax_info = plt.axes([0.22, 0.02, 0.15, 0.04])

        self.btn_prev = Button(ax_prev, '上一个')
        self.btn_next = Button(ax_next, '下一个')
        self.btn_info = Button(ax_info, '文件信息')

        # 绑定按钮事件
        self.btn_prev.on_clicked(self.on_prev_clicked)
        self.btn_next.on_clicked(self.on_next_clicked)
        self.btn_info.on_clicked(self.on_info_clicked)

        # 绘制当前文件的数据
        self.update_plot()

    def update_plot(self):
        """更新图形显示"""
        if self.ax is None:
            return

        # 清除当前图形
        self.ax.clear()

        # 绘制信号波形
        if self.signal_data is not None:
            self.ax.plot(self.signal_data, 'b-', linewidth=1, alpha=0.7, label='信号波形')

        # 绘制特征点
        if self.feature_points:
            j_indices = [point[0] for point in self.feature_points]
            i_indices = [point[1] for point in self.feature_points]
            k_indices = [point[2] for point in self.feature_points]

            # 绘制J峰（红色圆点）
            j_values = [self.signal_data[idx] for idx in j_indices]
            self.ax.scatter(j_indices, j_values, color='red', s=60, zorder=5,
                           marker='o', label=f'J峰 ({len(j_indices)}个)')

            # 绘制I点（绿色三角）
            i_values = [self.signal_data[idx] for idx in i_indices]
            self.ax.scatter(i_indices, i_values, color='green', s=60, zorder=5,
                           marker='^', label=f'I点 ({len(i_indices)}个)')

            # 绘制K点（蓝色方块）
            k_values = [self.signal_data[idx] for idx in k_indices]
            self.ax.scatter(k_indices, k_values, color='blue', s=60, zorder=5,
                           marker='s', label=f'K点 ({len(k_indices)}个)')

            # 绘制连接线
            for j_idx, i_idx, k_idx in self.feature_points:
                # I-J连接线（绿色虚线）
                self.ax.plot([i_idx, j_idx], [self.signal_data[i_idx], self.signal_data[j_idx]],
                            'g--', alpha=0.5, linewidth=1)
                # J-K连接线（蓝色虚线）
                self.ax.plot([j_idx, k_idx], [self.signal_data[j_idx], self.signal_data[k_idx]],
                            'b--', alpha=0.5, linewidth=1)

        # 设置图形属性
        file_info = f"文件: {self.current_filename} ({self.current_file_idx + 1}/{len(self.files)})"
        self.ax.set_title(f'血压波形特征点识别结果 (I-J-K) - {file_info}', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('采样点索引', fontsize=12)
        self.ax.set_ylabel('幅值', fontsize=12)
        self.ax.grid(True, alpha=0.3)
        self.ax.legend(loc='upper right')

        # 添加统计信息文本
        info_text = f"总计: {len(self.j_peaks)} 个J峰, {len(self.feature_points)} 组完整特征点"
        self.ax.text(0.02, 0.98, info_text, transform=self.ax.transAxes,
                    fontsize=10, verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

        # 刷新图形
        self.fig.canvas.draw()

    def on_prev_clicked(self, _):
        """上一个文件按钮点击事件"""
        self.prev_file()

    def on_next_clicked(self, _):
        """下一个文件按钮点击事件"""
        self.next_file()

    def on_info_clicked(self, _):
        """文件信息按钮点击事件"""
        info = f"当前文件: {self.current_filename}\n"
        info += f"文件索引: {self.current_file_idx + 1}/{len(self.files)}\n"
        info += f"信号长度: {len(self.signal_data) if self.signal_data is not None else 0}\n"
        info += f"J峰数量: {len(self.j_peaks)}\n"
        info += f"完整特征点: {len(self.feature_points)}\n"
        print(info)

    def run(self):
        """运行特征可视化"""
        try:
            # 检查是否有文件
            if len(self.files) == 0:
                print("错误：未找到任何数据文件")
                return

            # 加载第一个文件
            if not self.load_current_file():
                print("错误：无法加载第一个文件")
                return

            # 寻找I和K点
            self.find_ik_points()

            if not self.feature_points:
                print("未找到任何完整的I-J-K特征点组合，请排查问题")
                return

            # 设置并显示图形
            self.setup_plot()
            plt.show()

        except Exception as e:
            print(f"特征可视化运行时出错: {e}")
            import traceback
            traceback.print_exc()

class FunctionBranchManager:
    """
    功能分支管理器，管理三个主要功能模块

    这个类实现了一个菜单驱动的系统，包含以下功能：
    1. J检优化 - 交互式峰值检测和优化
    2. 特征示波 - 可视化I-J-K特征点
    3. 输出特征 - 导出特征数据

    设计原则：
    - 功能独立：每个功能模块相互独立，可单独运行
    - 数据共享：功能2可以调用功能1的结果
    """

    def __init__(self):
        # 硬编码的文件夹路径
        self.INPUT_FOLDER = r"D:\My_test\BCG血压算法库\血压采集\b"
        self.OUTPUT_FOLDER = r"D:\My_test\BCG血压算法库\血压采集\b\output1"

        # 功能模块实例
        self.j_optimizer = None  # 功能1：J检优化
        self.feature_visualizer = None  # 功能2：特征示波
        self.feature_exporter = None  # 功能3：输出特征

    def show_main_menu(self):
        """显示主菜单"""
        print("选择功能：")
        print("1. J检优化 - 交互式峰值检测和优化")
        print("2. 特征示波 - 可视化I-J-K特征点")
        print("3. 输出特征 - 检测并计算特征")
        print("0. 退出程序")

    def get_user_choice(self):
        """获取用户选择"""
        while True:
            try:
                choice = input("请输入选择 (0-3): ").strip()
                if choice in ['0', '1', '2', '3']:
                    return choice
                else:
                    print("无效选择，请输入 0、1、2 或 3")
            except KeyboardInterrupt:
                print("\n用户中断，退出程序")
                return '0'
            except Exception as e:
                print(f"输入错误: {e}")

    def run_j_optimization(self):
        """运行功能1：J检优化"""

        # 创建文件管理器和信号处理器
        file_manager = FileManager(self.INPUT_FOLDER, self.OUTPUT_FOLDER)
        self.j_optimizer = SignalPeakProcessor(file_manager)

        # 运行信号处理流程
        self.j_optimizer.run()

    def run_feature_visualization(self):
        """运行功能2：特征示波"""

        try:
            # 创建特征可视化器，支持文件导航
            self.feature_visualizer = FeatureVisualizer(self.INPUT_FOLDER, self.OUTPUT_FOLDER)
            self.feature_visualizer.run()

        except Exception as e:
            print(f"运行特征示波时出错: {e}")
            print("请检查数据文件和配置是否正确")
            import traceback
            traceback.print_exc()

    def run_feature_export(self):
        """运行功能3：输出特征"""
        print("\n启动功能3：输出特征")
        print("="*30)

        try:
            # 创建特征提取器
            feature_extractor = FeatureExtractor(self.INPUT_FOLDER, self.OUTPUT_FOLDER)
            feature_extractor.run()

        except Exception as e:
            print(f"运行特征输出时出错: {e}")
            print("请检查数据文件和配置是否正确")
            import traceback
            traceback.print_exc()

    def run(self):
        """运行主程序"""
        while True:
            self.show_main_menu()
            choice = self.get_user_choice()

            if choice == '0':
                print("程序结束")
                break
            elif choice == '1':
                self.run_j_optimization()
            elif choice == '2':
                self.run_feature_visualization()
            elif choice == '3':
                self.run_feature_export()

            # 功能执行完毕后，询问是否继续
            if choice in ['1', '2', '3']:
                print("\n" + "-"*30)
                continue_choice = input("是否返回主菜单？(y/n): ").strip().lower()
                if continue_choice != 'y':
                    print("程序结束")
                    break

if __name__ == "__main__":

    manager = FunctionBranchManager()
    manager.run()