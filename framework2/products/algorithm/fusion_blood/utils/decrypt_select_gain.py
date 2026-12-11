# 基于老版本程序，现在支持数据形式"波形 增益等级"
# 以不同颜色区分波形中的增益等级，以方便划取
# 会自动寻找子文件夹下所有符合命名规则的原始数据进行处理
# 后续特征处理中已经有缩放倍率，因此在这里如果没有特殊用途请勿选择应用缩放倍率

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('TKAgg')
from crypt_alg import CryptAlg
import os
import sys
import glob
import matplotlib.patches as patches
import re

folder_path = r'D:\My_test\BCG血压算法库\血压采集\b\mrh'

# 中文显示设置
plt.rcParams['font.sans-serif'] = ['SimHei', 'Songti SC', 'STFangsong']
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号

# 增益等级对应的放大倍率字典
GAIN_FACTORS = {
    1: 100,    # 无增益
    2: 200,    # 2倍放大
    3: 314,    # 相对于等级2再放大1.57倍
    4: 414,    # 依此类推
    5: 547,
    6: 733,
    7: 1334,
    8: 2601
}

# 增益等级对应的颜色
GAIN_COLORS = {
    1: 'lightgreen',
    2: 'skyblue',
    3: 'orange',
    4: 'pink',
    5: 'lightcoral',
    6: 'violet',
    7: 'lightgoldenrodyellow',
    8: 'paleturquoise'
}

# 全局变量，控制数据处理方式
SUBTRACT_HALF_SCALE = None  # 是否减去满量程的一半
APPLY_GAIN_CORRECTION = None  # 是否应用增益校正

def ask_user_preferences():
    """询问用户数据处理偏好"""
    global SUBTRACT_HALF_SCALE, APPLY_GAIN_CORRECTION
    
    # 询问是否需要减去满量程的一半
    if SUBTRACT_HALF_SCALE is None:
        while True:
            user_input = input("\n是否需要减去满量程的一半 (8191)? (y/n): ").strip().lower()
            if user_input in ['y', 'yes', '是', '1']:
                SUBTRACT_HALF_SCALE = True
                print("将减去满量程的一半 (8191)")
                break
            elif user_input in ['n', 'no', '否', '0']:
                SUBTRACT_HALF_SCALE = False
                print("将使用原始值，不减去满量程的一半")
                break
            else:
                print("无效输入，请输入 y 或 n")
    
    # 询问是否需要根据增益表进行数据缩放
    if APPLY_GAIN_CORRECTION is None:
        while True:
            user_input = input("\n是否需要根据增益表对数据进行缩放? (y/n): ").strip().lower()
            if user_input in ['y', 'yes', '是', '1']:
                APPLY_GAIN_CORRECTION = True
                print("将根据增益表对数据进行缩放")
                break
            elif user_input in ['n', 'no', '否', '0']:
                APPLY_GAIN_CORRECTION = False
                print("不进行增益缩放")
                break
            else:
                print("无效输入，请输入 y 或 n")
    
    return SUBTRACT_HALF_SCALE, APPLY_GAIN_CORRECTION

def parse_entcrypt_data(filename, sep=' ', is_ms=True):
    """
    解析加密数据
    filename:   加密数据文件名
    sep:        加密数据文件分隔符
    is_ms:      是否为毫秒级时间戳
    """
    try:
        with open(filename, 'r', encoding='gbk') as f:
            data = f.readlines()
            
        platform = sys.platform
        if platform == 'win32':
            dll_file = r"D:\My_test\BCG血压算法库\Fusion 提测\decrypt\libs\libcrypt_alg.dll"
        elif platform == 'darwin':
            dll_file = "libs/libcrypt_alg.dylib"
        else:
            print(f"暂不支持该平台: {platform}")
            return
            
        crypt_alg = CryptAlg(dll_file)
        hr_bcg = []
        resp_bcg = []
        hr_ts = []
        resp_ts = []
        cal_info = []
        bp_info = []
        
        for i in range(len(data)):
            try:
                line = data[i].strip().split(sep)
                
                # 检查行格式是否正确
                if len(line) < 5:
                    print(f"警告: 第 {i+1} 行格式不正确，跳过此行: {line}")
                    continue
                    
                try:
                    ts = int(line[0])
                    if not is_ms:
                        ts = ts * 1000
                except ValueError:
                    print(f"警告: 第 {i+1} 行时间戳格式错误，跳过此行: {line[0]}")
                    continue
                
                try:
                    sbp = int(line[3])
                    dbp = int(line[4])
                    if sbp > 0 and dbp > 0:
                        bp_info.append({
                            'curr_bcg_num': len(hr_bcg),
                            'sbp': sbp,
                            'dbp': dbp
                        })
                except (ValueError, IndexError):
                    # 血压值解析错误，但不影响主要数据处理
                    print(f"警告: 第 {i+1} 行血压值格式错误，忽略血压信息")
                
                # 检查加密数据是否存在
                if len(line) <= 2 or not line[2]:
                    print(f"警告: 第 {i+1} 行没有加密数据，跳过此行")
                    continue
                    
                try:
                    # 解析16进制数据
                    hex_data = line[2]
                    parsed_line = []
                    for j in range(0, len(hex_data), 2):
                        if j+1 < len(hex_data):  # 确保有足够的字符
                            try:
                                byte_val = eval('0x' + hex_data[j:j+2])
                                parsed_line.append(byte_val)
                            except Exception as e:
                                print(f"警告: 第 {i+1} 行解析16进制数据错误: {hex_data[j:j+2]}, {e}")
                                continue
                    
                    if not parsed_line:
                        print(f"警告: 第 {i+1} 行16进制数据解析失败，跳过此行")
                        continue
                        
                    line = parsed_line
                    
                    if len(line) < 1:
                        print(f"警告: 第 {i+1} 行解析后数据为空，跳过此行")
                        continue
                        
                    if line[0] == 0x01:
                        # hr bcg
                        try:
                            if len(line) < 3:
                                print(f"警告: 第 {i+1} 行心率数据格式错误，跳过此行")
                                continue
                                
                            decrypted_line = crypt_alg.decrypt(line[2:])
                            
                            for j in range(1, len(decrypted_line), 2):
                                if j+1 < len(decrypted_line):
                                    bcg = decrypted_line[j] * 256 + decrypted_line[j+1]
                                    hr_bcg.append(bcg)
                            hr_ts.append(ts)
                        except Exception as e:
                            print(f"警告: 第 {i+1} 行心率数据解密或处理错误: {e}")
                            continue
                            
                    elif line[0] == 0x04:
                        # resp bcg
                        try:
                            if len(line) < 3:
                                print(f"警告: 第 {i+1} 行呼吸数据格式错误，跳过此行")
                                continue
                                
                            decrypted_line = crypt_alg.decrypt(line[2:])
                            
                            for j in range(1, len(decrypted_line), 2):
                                if j+1 < len(decrypted_line):
                                    bcg = decrypted_line[j] * 256 + decrypted_line[j+1]
                                    resp_bcg.append(bcg)
                            resp_ts.append(ts)
                        except Exception as e:
                            print(f"警告: 第 {i+1} 行呼吸数据解密或处理错误: {e}")
                            continue
                            
                    elif line[0] == 0x06:
                        try:
                            if len(line) < 3:
                                print(f"警告: 第 {i+1} 行算法数据格式错误，跳过此行")
                                continue
                                
                            decrypted_line = crypt_alg.decrypt(line[2:])
                            
                            if len(decrypted_line) < 4:
                                print(f"警告: 第 {i+1} 行算法数据解密后格式错误，跳过此行")
                                continue
                                
                            status = decrypted_line[0]
                            quality = decrypted_line[1]
                            hr = decrypted_line[2]
                            resp = decrypted_line[3]
                            
                            bcg_gain = -1
                            resp_gain = -1
                            if len(decrypted_line) > 14:
                                bcg_gain = decrypted_line[13]
                                resp_gain = decrypted_line[14]
                            cal_info.append([ts, status, quality, hr, resp, bcg_gain, resp_gain])
                        except Exception as e:
                            print(f"警告: 第 {i+1} 行算法数据解密或处理错误: {e}")
                            continue
                except Exception as e:
                    print(f"警告: 第 {i+1} 行数据处理时发生未知错误: {e}")
                    continue
            except Exception as e:
                print(f"警告: 处理第 {i+1} 行时发生错误: {e}")
                continue
        
        # 检查解析结果
        if not hr_bcg:
            print("错误: 没有解析到任何心率BCG数据")
            return None
            
        if not hr_ts:
            print("错误: 没有解析到任何心率时间戳数据")
            return None
            
        print(f"解析完成: 心率BCG数据 {len(hr_bcg)} 点, 心率时间戳 {len(hr_ts)} 个, 算法信息 {len(cal_info)} 条")
            
        return {
            'hr_bcg':   np.array(hr_bcg),       # 心率的 BCG 原始数据
            'resp_bcg': np.array(resp_bcg),     # 呼吸的 BCG 原始数据
            'hr_ts':    np.array(hr_ts),        # 心率的采样时间戳
            'resp_ts':  np.array(resp_ts),      # 呼吸的采样时间戳
            'cal_info': np.array(cal_info),     # 算法算出来的各种数据
            'bp_info': bp_info                  # 手动记录的血压值
        }
    except Exception as e:
        import traceback
        print(f"解析文件 {filename} 时发生错误: {e}")
        traceback.print_exc()
        return None

def adjust_by_gain(data):
    """
    根据增益等级和用户选择调整数据
    
    参数:
    data: 包含BCG数据和增益等级的二维数组 [hr_bcg值, 增益等级]
    
    返回:
    adjusted_data: 调整后的数据数组
    """
    # 过滤掉增益为-1或0的数据点
    valid_indices = (data[:, 1] > 0) & (data[:, 1] <= 8)
    filtered_data = data[valid_indices]
    
    if len(filtered_data) == 0:
        print("警告: 过滤后没有有效数据点，无法处理")
        return np.array([])
    
    # 创建输出数组
    y_data = np.zeros(len(filtered_data), dtype=np.int32)
    
    # 对每个有效的数据点应用校正
    for i in range(len(filtered_data)):
        bcg_value = filtered_data[i, 0]
        gain_level = int(filtered_data[i, 1])
        
        # 如果需要减去满量程的一半
        if SUBTRACT_HALF_SCALE:
            bcg_value = bcg_value - 8191
        
        # 如果需要应用增益校正且增益等级有效
        if APPLY_GAIN_CORRECTION and gain_level in GAIN_FACTORS:
            # 执行缩放
            y_data[i] = (bcg_value * 100) // GAIN_FACTORS[gain_level]
        else:
            # 不进行增益校正
            y_data[i] = bcg_value
    
    return y_data

def find_nearest_bp_label(x_data, y_data, bp_info, end_x):
    """
    找到指定x坐标附近的血压标签，优先寻找右侧最近的，如果没有则寻找左侧最近的
    
    参数:
    x_data: X轴数据
    y_data: Y轴数据
    bp_info: 血压信息列表
    end_x: 结束x坐标
    
    返回:
    (nearest_label, nearest_info): 最近的血压标签和对应的信息
    """
    if not bp_info:
        return "unknown", None
    
    # 1. 先找右侧最近的血压标签
    min_right_dist = float('inf')
    right_label = None
    right_info = None
    
    # 2. 同时也找左侧最近的血压标签
    min_left_dist = float('inf')
    left_label = None
    left_info = None
    
    for info in bp_info:
        idx = info['curr_bcg_num']
        
        # 右侧标签
        if idx >= end_x:
            dist = idx - end_x
            if dist < min_right_dist:
                min_right_dist = dist
                right_label = f"{info['sbp']}-{info['dbp']}"
                right_info = info
        # 左侧标签
        else:
            dist = end_x - idx
            if dist < min_left_dist:
                min_left_dist = dist
                left_label = f"{info['sbp']}-{info['dbp']}"
                left_info = info
    
    # 3. 优先使用右侧标签，其次使用左侧标签
    if min_right_dist != float('inf'):
        return right_label, right_info
    elif min_left_dist != float('inf'):
        return left_label, left_info
    else:
        # 如果都没找到，返回unknown
        return "unknown", None

def save_selected_data_with_gain(x_data, y_data, gains, start_x, end_x, bp_info, output_dir):
    """
    保存选中的数据段，包含增益信息
    
    参数:
    x_data: X轴数据
    y_data: Y轴数据
    gains: 增益等级数据
    start_x: 起始x坐标
    end_x: 结束x坐标
    bp_info: 血压信息列表
    output_dir: 输出目录
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 提取选中的数据段
    start_idx = int(np.abs(x_data - start_x).argmin())
    end_idx = int(np.abs(x_data - end_x).argmin())
    selected_data = y_data[start_idx:end_idx+1].copy()  # 波形数据
    selected_gains = gains[start_idx:end_idx+1]  # 增益数据
    
    # 如果需要进行数据调整
    if SUBTRACT_HALF_SCALE or APPLY_GAIN_CORRECTION:
        # 创建包含波形和增益的二维数组
        combined_data = np.column_stack((selected_data, selected_gains))
        # 应用校正
        selected_data = adjust_by_gain(combined_data)
    
    # 检查该段是否存在增益变动
    unique_gains = set(selected_gains)
    valid_gains = [g for g in unique_gains if g > 0 and g <= 8]  # 过滤掉无效增益
    
    # 确定文件名前缀
    if len(valid_gains) == 1:
        # 只有一种增益等级
        prefix = f"gain{valid_gains.pop()}"
    else:
        # 多种增益等级
        prefix = "gainX"
    
    # 找到最近的血压标签
    label, info = find_nearest_bp_label(x_data, y_data, bp_info, end_x)
    
    # 创建基础输出文件名
    if label == "unknown":
        print("未找到血压标签，将使用'labelless'作为标签名")
        label = "labelless"
    
    base_filename = f"{prefix}-{label}.txt"
    output_file = os.path.join(output_dir, base_filename)
    
    # 如果文件已存在，添加序号
    if os.path.exists(output_file):
        # 查找已有的同名文件，确定下一个序号
        name_pattern = f"{prefix}-{label}_*.txt"
        existing_files = glob.glob(os.path.join(output_dir, name_pattern))
        
        # 提取现有文件的序号
        existing_counters = []
        for file in existing_files:
            basename = os.path.basename(file)
            match = re.search(r'_(\d+)\.txt$', basename)
            if match:
                existing_counters.append(int(match.group(1)))
        
        # 确定下一个序号
        next_counter = 1
        if existing_counters:
            next_counter = max(existing_counters) + 1
        
        # 创建新文件名
        name, ext = os.path.splitext(base_filename)
        base_filename = f"{name}_{next_counter}{ext}"
        output_file = os.path.join(output_dir, base_filename)
    
    # 将选中的数据段和增益等级保存到文件中
    # 每行格式：数据点 增益等级
    output_data = np.column_stack((selected_data, selected_gains))
    np.savetxt(output_file, output_data, fmt='%d')
    
    # 生成处理状态信息
    status_info = []
    if SUBTRACT_HALF_SCALE:
        status_info.append("减去满量程一半")
    else:
        status_info.append("原始值")
    
    if APPLY_GAIN_CORRECTION:
        status_info.append("增益校正")
    else:
        status_info.append("无增益校正")
    
    status_str = " + ".join(status_info)
    print(f"已保存选中的数据段到: {base_filename} ({status_str})")

def highlight_gain_regions(ax, x_data, gain_data, y_min, y_max):
    """
    在图上使用不同颜色高亮显示不同增益等级的区域
    
    参数:
    ax: matplotlib坐标轴对象
    x_data: X轴数据（索引）
    gain_data: 增益等级数据
    y_min: Y轴最小值
    y_max: Y轴最大值
    """
    if len(x_data) == 0 or len(gain_data) == 0:
        print("没有有效的数据点用于高亮区域")
        return
    
    # 寻找增益变化的位置
    gain_changes = []
    current_gain = gain_data[0]
    start_idx = 0
    
    for i in range(1, len(gain_data)):
        if gain_data[i] != current_gain:
            # 记录上一段区域 [起始索引, 结束索引, 增益等级]
            gain_changes.append((start_idx, i-1, current_gain))
            current_gain = gain_data[i]
            start_idx = i
    
    # 添加最后一段区域
    gain_changes.append((start_idx, len(gain_data)-1, current_gain))
    
    # 为每个增益等级创建一个有色区域
    for start_idx, end_idx, gain in gain_changes:
        if gain > 0 and gain <= 8 and start_idx <= end_idx:
            # 获取该增益等级对应的颜色
            color = GAIN_COLORS.get(gain, 'lightgray')
            
            # 创建矩形区域
            start_x = x_data[start_idx]
            end_x = x_data[end_idx]
            width = end_x - start_x
            
            # 绘制半透明区域
            rect = patches.Rectangle(
                (start_x, y_min), width, y_max - y_min,
                color=color, alpha=0.3, zorder=0  # zorder=0确保在波形后面
            )
            ax.add_patch(rect)
            
            # 在区域中间添加增益标签
            mid_x = (start_x + end_x) / 2
            # 只有较大区域才显示标签
            if width > 200:
                label_y = y_min + (y_max - y_min) * 0.1  # 在底部附近显示
                ax.text(mid_x, label_y, f"增益{gain}", 
                       color='black', fontsize=8, ha='center', va='center',
                       bbox=dict(facecolor='white', alpha=0.5, boxstyle='round'),
                       zorder=5)
    
    # 添加增益等级图例
    legend_handles = []
    for gain in sorted(GAIN_COLORS.keys()):
        color = GAIN_COLORS[gain]
        patch = patches.Patch(color=color, alpha=0.3, label=f'增益 {gain}')
        legend_handles.append(patch)
    
    if legend_handles:
        # 在坐标轴右侧添加图例
        ax.legend(handles=legend_handles, title="增益等级", 
                  loc='upper right', bbox_to_anchor=(1.0, 1.0))

def show_interactive_plot(x_data, y_data, gain_data, bp_info=None, output_dir=None):
    """
    显示交互式波形图，支持数据段选择
    
    参数:
    x_data: X轴数据（时间/样本点）
    y_data: Y轴数据（波形值）
    gain_data: 增益等级数据
    bp_info: 血压信息列表
    output_dir: 输出目录
    """
    # 创建图形和坐标轴
    fig, ax = plt.subplots(figsize=(14, 6))
    
    # 高亮显示不同增益等级的区域
    highlight_gain_regions(ax, x_data, gain_data, np.min(y_data), np.max(y_data))
    
    # 绘制波形线
    line, = ax.plot(x_data, y_data, label='信号数据(已校正增益)', color='black', linewidth=0.8, zorder=10)
    
    # 绘制血压标记
    if bp_info:
        for info in bp_info:
            idx = info['curr_bcg_num']
            sbp = info['sbp']
            dbp = info['dbp']
            # 绘制红线
            ax.vlines(idx, ymin=np.min(y_data), ymax=np.max(y_data), 
                     color='r', linewidth=2, zorder=20)
            
            # 在红线左侧左上方添加血压标签文本
            y_pos = np.max(y_data) * 0.95  # 放在顶部稍微偏下的位置
            ax.text(idx - 20, y_pos, f'{sbp}/{dbp}mmHg', 
                    color='r', fontsize=9, fontweight='bold',
                    horizontalalignment='right', verticalalignment='top',
                    bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=2),
                    zorder=20)
    
    # 初始化变量
    press_x = None
    original_xlim = ax.get_xlim()
    zoom_factor = 1.1
    right_press_x = None  # 右键按下时的起始点
    right_release_x = None  # 右键释放时的结束点
    selection_rect = None  # 选区矩形
    
    # 初始化附着点（红色标记）
    highlight_point, = ax.plot([], [], 'ro', markersize=5, visible=False, zorder=30)
    
    def on_press(event):
        nonlocal press_x, original_xlim, right_press_x, selection_rect
        if event.inaxes == ax:
            if event.button == 1:  # 左键按下
                press_x = event.xdata
                original_xlim = ax.get_xlim()
                highlight_point.set_visible(False)  # 拖动时隐藏附着点
            elif event.button == 3:  # 右键按下
                right_press_x = event.xdata
                # 创建选区矩形
                selection_rect = plt.Rectangle((right_press_x, np.min(y_data)), 
                                              0, np.max(y_data) - np.min(y_data), 
                                              color='yellow', alpha=0.5, zorder=25)
                ax.add_patch(selection_rect)
        plt.draw()
    
    def on_motion(event):
        nonlocal press_x, right_press_x, selection_rect
        if event.inaxes != ax:
            return
        if press_x is not None and event.button == 1:  # 左键拖动
            dx = event.xdata - press_x
            new_left = original_xlim[0] - dx
            new_right = original_xlim[1] - dx
            ax.set_xlim(new_left, new_right)
            plt.draw()
        elif right_press_x is not None and event.button == 3:  # 右键拖动
            # 更新选区矩形
            width = event.xdata - right_press_x
            selection_rect.set_width(width)
            plt.draw()
    
    def on_release(event):
        nonlocal press_x, right_press_x, right_release_x, selection_rect
        if event.inaxes == ax:
            if event.button == 1:  # 左键释放
                press_x = None
            elif event.button == 3:  # 右键释放
                right_release_x = event.xdata
                # 获取选区范围
                start_x = min(right_press_x, right_release_x)
                end_x = max(right_press_x, right_release_x)
                
                # 获取选中区域的增益信息
                start_idx = np.abs(x_data - start_x).argmin()
                end_idx = np.abs(x_data - end_x).argmin()
                selected_gains = gain_data[start_idx:end_idx+1]
                unique_gains = set(selected_gains)
                valid_gains = [g for g in unique_gains if g > 0 and g <= 8]
                
                # 显示选区中的增益等级
                gain_info = ", ".join([f"增益{g}" for g in sorted(valid_gains) if g > 0 and g <= 8])
                if len(valid_gains) > 1:
                    plt.figtext(0.5, 0.03, f"警告: 选区包含多个增益等级: {gain_info}", 
                                ha='center', color='red', fontsize=10)
                else:
                    plt.figtext(0.5, 0.03, f"选区增益等级: {gain_info}", 
                                ha='center', color='green', fontsize=10)
                
                # 检查是否有血压标签
                label, _ = find_nearest_bp_label(x_data, y_data, bp_info, end_x)
                if label == "unknown":
                    plt.figtext(0.5, 0.05, "注意: 未找到血压标签，将使用'labelless'作为文件名", 
                                ha='center', color='blue', fontsize=10)
                
                # 删除选区矩形
                selection_rect.remove()
                selection_rect = None
                # 保存选中的数据段（带增益信息）
                if output_dir:
                    save_selected_data_with_gain(x_data, y_data, gain_data, start_x, end_x, bp_info, output_dir)
                right_press_x = None
                right_release_x = None
        plt.draw()
    
    def on_scroll(event):
        if event.inaxes != ax:
            return
        scale_factor = 1/zoom_factor if event.button == 'up' else zoom_factor
        
        # 获取当前坐标范围和鼠标位置
        current_xlim = ax.get_xlim()
        mouse_x = event.xdata
        
        # 计算新的坐标范围
        new_width = (current_xlim[1] - current_xlim[0]) * scale_factor
        new_left = mouse_x - (mouse_x - current_xlim[0]) * scale_factor
        new_right = mouse_x + (current_xlim[1] - mouse_x) * scale_factor
        
        ax.set_xlim(new_left, new_right)
        plt.draw()
    
    def on_mouse_move(event):
        if event.inaxes == ax:
            # 找到最近的X索引
            mouse_x = event.xdata
            idx = np.abs(x_data - mouse_x).argmin()
            
            # 更新红色附着点位置
            highlight_point.set_data([x_data[idx]], [y_data[idx]])
            highlight_point.set_visible(True)
            
            # 显示坐标和增益信息
            current_gain = int(gain_data[idx])
            gain_info = f"增益: {current_gain}" if current_gain > 0 and current_gain <= 8 else "增益: 无效"
            
            # 添加增益等级对应的颜色显示
            if current_gain > 0 and current_gain <= 8:
                color_name = GAIN_COLORS.get(current_gain, "未知")
                gain_info += f" ({color_name})"
                
            ax.set_title(f'x={x_data[idx]:.2f}, y={y_data[idx]:.2f}, {gain_info}')
            plt.draw()
    
    # 连接事件
    fig.canvas.mpl_connect('button_press_event', on_press)
    fig.canvas.mpl_connect('button_release_event', on_release)
    fig.canvas.mpl_connect('motion_notify_event', on_motion)
    fig.canvas.mpl_connect('scroll_event', on_scroll)
    fig.canvas.mpl_connect('motion_notify_event', on_mouse_move)
    
    # 显示操作提示
    plt.figtext(0.5, 0.01, 
                "左键拖动平移图像 | 滚轮缩放 | 右键划选数据段 | 不同颜色区域表示不同增益等级", 
                ha='center', color='blue')
    
    # 调整图形布局以适应更多控件
    plt.tight_layout()
    plt.subplots_adjust(bottom=0.12)  # 为底部文字留出更多空间
    plt.show()

def process_file(filename, sep=' ', is_ms=True):
    """
    处理单个文件：解密、增益校准并显示波形
    
    参数:
    filename: 输入文件名
    sep: 文件分隔符
    is_ms: 是否为毫秒级时间戳
    """
    print(f"\n处理文件: {filename}")
    
    # 解析加密数据
    info = parse_entcrypt_data(filename, sep, is_ms)
    if not info:
        print("解析数据失败")
        return
        
    # 检查是否有足够的数据进行处理
    if len(info.get('hr_bcg', [])) == 0:
        print("警告: 没有心率BCG数据，无法处理")
        return
        
    if len(info.get('hr_ts', [])) == 0:
        print("警告: 没有心率时间戳数据，无法处理")
        return
        
    print(f"数据概况: hr_bcg长度: {len(info['hr_bcg'])}, hr_ts长度: {len(info['hr_ts'])}")
    
    # 创建时间戳有序的增益变更记录
    gain_change_records = []
    previous_gain = -1
    try:
        for cal in info['cal_info']:
            if len(cal) < 6:
                print(f"警告: 算法信息格式不完整，跳过: {cal}")
                continue
                
            ts = cal[0]
            bcg_gain = cal[5]
            
            # 验证增益值有效性
            if not isinstance(bcg_gain, (int, np.integer)) or bcg_gain < 1 or bcg_gain > 8:
                continue
                
            if bcg_gain != -1 and bcg_gain != previous_gain:
                gain_change_records.append((ts, bcg_gain))
                previous_gain = bcg_gain
    except Exception as e:
        print(f"处理增益变更记录时出错: {e}")
    
    # 按时间戳排序
    gain_change_records.sort(key=lambda x: x[0])
    
    # 验证增益记录
    if not gain_change_records:
        print("警告: 没有有效的增益变更记录")
        # 添加一个默认增益记录，使用增益等级1
        gain_change_records = [(info['hr_ts'][0] if len(info['hr_ts']) > 0 else 0, 1)]
    
    print(f"增益变更记录: {gain_change_records}")
    
    # 创建统一的输出目录，不再按原文件位置创建子目录
    # base_output_dir = os.path.join(os.path.dirname(os.path.dirname(filename)), 'selected_with_gain')
    # os.makedirs(base_output_dir, exist_ok=True)
    # 处理后放在子目录中
    base_output_dir = os.path.join(os.path.dirname(filename), 'selected_with_gain')
    os.makedirs(base_output_dir, exist_ok=True)
    
    # 准备数据
    # 限制处理的数据点数量，防止内存溢出
    max_data_points = 500000  # 设置一个合理的上限，如50万个点
    if len(info['hr_bcg']) > max_data_points:
        print(f"警告: 数据点数量过多 ({len(info['hr_bcg'])}), 将只处理前 {max_data_points} 个点")
        info['hr_bcg'] = info['hr_bcg'][:max_data_points]
        
    x_data = np.arange(len(info['hr_bcg']))
    y_data = np.zeros(len(info['hr_bcg']), dtype=np.int32)
    gain_data = np.zeros(len(info['hr_bcg']), dtype=np.int32)  # 存储增益信息
    
    # 对每个数据点提取增益信息
    for i in range(len(info['hr_bcg'])):
        try:
            # 获取当前hr_bcg对应的时间戳
            if len(info['hr_ts']) == 0:
                print("错误: 没有时间戳数据，无法继续处理")
                return
                
            # 如果hr_bcg和hr_ts长度相同，直接使用相同索引
            if len(info['hr_bcg']) == len(info['hr_ts']):
                ts_index = i
            else:
                # 否则，计算对应的时间戳索引
                ratio = len(info['hr_bcg']) / len(info['hr_ts'])
                ts_index = min(int(i / ratio), len(info['hr_ts']) - 1)
                
            current_ts = info['hr_ts'][ts_index]
            
            # 寻找最近的过去时刻的增益等级
            current_gain = gain_change_records[0][1]  # 默认使用第一个记录的增益
            
            # 二分查找最接近但不超过当前时间戳的增益记录
            left, right = 0, len(gain_change_records) - 1
            while left <= right:
                mid = (left + right) // 2
                if gain_change_records[mid][0] <= current_ts:
                    current_gain = gain_change_records[mid][1]
                    left = mid + 1
                else:
                    right = mid - 1
            
            # 存储增益等级
            gain_data[i] = current_gain
            
            # 存储原始数据
            y_data[i] = info['hr_bcg'][i]
            
        except IndexError as e:
            print(f"警告: 处理索引 {i} 时出现索引错误: {e}")
            print(f"hr_bcg长度: {len(info['hr_bcg'])}, hr_ts长度: {len(info['hr_ts'])}")
            # 对于错误的数据点，设置为默认值
            gain_data[i] = -1
            y_data[i] = 0
        except Exception as e:
            print(f"警告: 处理数据点 {i} 时出现未知错误: {e}")
            gain_data[i] = -1
            y_data[i] = 0
    
    # 过滤掉增益为-1的数据点
    valid_indices = np.where(gain_data > 0)[0]  # 仅保留增益有效的数据点
    
    # 检查是否有足够的有效数据点
    if len(valid_indices) == 0:
        print("警告: 没有有效的增益数据点")
        # 尝试使用所有数据点，不进行过滤
        print("尝试使用所有数据点，不进行增益过滤...")
        valid_indices = np.arange(len(x_data))
        
    if len(valid_indices) < 100:  # 至少需要100个点才有意义
        print(f"警告: 有效数据点太少 ({len(valid_indices)}个)，可能无法正常显示")
        
    # 过滤数据
    try:
        x_data = x_data[valid_indices]
        y_data = y_data[valid_indices]
        gain_data = gain_data[valid_indices]
        
        print(f"过滤后数据点数量: {len(x_data)}")
    except Exception as e:
        print(f"过滤数据时出错: {e}")
        # 如果过滤失败，使用原始数据
        x_data = np.arange(len(info['hr_bcg']))
        # 确保y_data和gain_data长度匹配
        if len(y_data) != len(x_data):
            y_data = np.zeros(len(x_data))
        if len(gain_data) != len(x_data):
            gain_data = np.ones(len(x_data))  # 默认使用增益等级1
    
    # 更新血压标记的索引
    bp_info = info.get('bp_info', [])  # 如果没有bp_info，使用空列表
    if bp_info:
        updated_bp_info = []
        for bp in bp_info:
            try:
                # 找到原始索引在有效索引中的位置
                orig_idx = bp['curr_bcg_num']
                
                # 检查索引是否在有效范围内
                if orig_idx >= len(info['hr_bcg']):
                    print(f"警告: 血压标记索引 {orig_idx} 超出范围，跳过")
                    continue
                
                # 查找最接近的有效索引
                if len(valid_indices) > 0:
                    new_idx = np.searchsorted(valid_indices, orig_idx)
                    
                    # 确保新索引在有效范围内
                    if new_idx >= len(valid_indices):
                        new_idx = len(valid_indices) - 1
                        
                    # 检查是否找到了精确匹配
                    if new_idx < len(valid_indices) and valid_indices[new_idx] == orig_idx:
                        bp['curr_bcg_num'] = new_idx
                    else:
                        # 找到最接近的有效索引
                        if new_idx > 0:
                            # 检查哪个更接近
                            if new_idx < len(valid_indices):
                                idx1 = valid_indices[new_idx-1]
                                idx2 = valid_indices[new_idx]
                                if abs(orig_idx - idx1) <= abs(orig_idx - idx2):
                                    bp['curr_bcg_num'] = new_idx - 1
                                else:
                                    bp['curr_bcg_num'] = new_idx
                            else:
                                bp['curr_bcg_num'] = new_idx - 1
                        else:
                            bp['curr_bcg_num'] = 0
                else:
                    # 如果没有有效索引，使用原始索引的比例
                    if len(info['hr_bcg']) > 0:
                        ratio = len(x_data) / len(info['hr_bcg'])
                        bp['curr_bcg_num'] = min(int(orig_idx * ratio), len(x_data) - 1)
                    else:
                        bp['curr_bcg_num'] = 0
                
                # 确保索引在有效范围内
                bp['curr_bcg_num'] = max(0, min(bp['curr_bcg_num'], len(x_data) - 1))
                updated_bp_info.append(bp)
            except Exception as e:
                print(f"更新血压标记时出错: {e}")
        
        # 使用更新后的血压信息
        bp_info = updated_bp_info
    
    print(f"数据点数量: {len(y_data)}")
    print(f"数据范围: [{np.min(y_data) if len(y_data) > 0 else 0}, {np.max(y_data) if len(y_data) > 0 else 0}]")
    
    # 显示交互式波形图
    try:
        show_interactive_plot(x_data, y_data, gain_data, bp_info, base_output_dir)
    except Exception as e:
        import traceback
        print(f"显示波形图时出错: {e}")
        traceback.print_exc()

def process_file_list(folder_path):
    """
    处理指定文件夹中的所有加密txt文件
    
    参数:
    folder_path: 包含加密txt文件的文件夹路径
    """
    # 确保路径存在
    if not os.path.exists(folder_path):
        print(f"错误: 路径 {folder_path} 不存在!")
        return
    
    # 查找所有加密的txt文件
    txt_files = glob.glob(os.path.join(folder_path, "**/*-ecg.txt"), recursive=True)
    if not txt_files:
        print(f"在 {folder_path} 及其子文件夹中未找到加密的txt文件!")
        return
    
    print(f"\n找到 {len(txt_files)} 个加密的txt文件")
    
    # 询问用户数据处理偏好
    ask_user_preferences()
    
    # 处理每个文件
    for file in txt_files:
        try:
            process_file(file)
        except Exception as e:
            import traceback
            print(f"处理文件 {file} 时出错: {e}")
            traceback.print_exc()
            print("继续处理下一个文件...")

if __name__ == "__main__":
    # 直接指定要处理的文件夹路径
    folder_path = folder_path
    process_file_list(folder_path)
