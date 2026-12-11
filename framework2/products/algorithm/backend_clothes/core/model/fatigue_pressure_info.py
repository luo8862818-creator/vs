# -*- coding: utf-8 -*-
"""
疲劳压力指数数据类

模仿 sleep_info.py 的设计：
- 业务类调用后直接返回本类对象
- 默认直接调用 FatiguePressureUtil 绘制随时间变化的变化图
- 变化图输出到 output 目录
- 自动附加到 Allure 报告
"""
import os

from core.utils.logger import Logger
from core.utils.fatigue_pressure_util import FatiguePressureUtil


class FatiguePressureData(Logger):
    """
    疲劳压力指数数据类

    封装随时间变化的疲劳指数或压力指数数据，支持列表访问和汇总统计。
    默认直接调用 FatiguePressureUtil 绘制随时间变化的变化图并附加到 Allure 报告。
    """

    INDEX_TYPE_FATIGUE = 'fatigue'   # 疲劳指数
    INDEX_TYPE_PRESSURE = 'pressure'  # 压力指数

    def __init__(self, values: list, timestamps: list, index_type: str, enable_plot: bool = True):
        """
        初始化疲劳压力指数数据

        :param values: 指数值列表
        :param timestamps: 对应时间戳列表（毫秒）
        :param index_type: 指数类型 ('fatigue' 或 'pressure')
        :param enable_plot: 是否自动触发绘图（默认 True）
        """
        super().__init__(log_file="logs/fatigue_pressure_data.log", log_level="DEBUG")
        # 数据模型在 DLL 调用后构造，禁用自动日志避免回调崩溃
        self._auto_log_disabled = True

        if index_type not in (self.INDEX_TYPE_FATIGUE, self.INDEX_TYPE_PRESSURE):
            raise ValueError(f"无效的指数类型: {index_type}，应为 'fatigue' 或 'pressure'")

        if len(values) != len(timestamps):
            raise ValueError(f"values 长度({len(values)})与 timestamps 长度({len(timestamps)})不匹配")

        self._values = list(values)
        self._timestamps = list(timestamps)
        self._index_type = index_type
        self._util = FatiguePressureUtil()

        # 默认直接调用工具类生成变化图并附加到 Allure 报告
        if enable_plot and self._values:
            self._plot_and_attach()

    def _plot_and_attach(self):
        """生成变化图并附加到 Allure 报告"""
        try:
            plot_path = self._util.plot_index_trend(self)
            if plot_path and os.path.exists(plot_path):
                if self._allure:
                    try:
                        attach_name = '疲劳指数变化图' if self._index_type == self.INDEX_TYPE_FATIGUE else '压力指数变化图'
                        self._allure.attach.file(
                            plot_path,
                            name=attach_name,
                            attachment_type=self._allure.attachment_type.PNG
                        )
                    except Exception:
                        pass
        except Exception as e:
            self.log_error(f"生成变化图失败: {e}")

    @property
    def values(self) -> list:
        """获取指数值列表"""
        return self._values

    @property
    def timestamps(self) -> list:
        """获取时间戳列表"""
        return self._timestamps

    @property
    def index_type(self) -> str:
        """获取指数类型"""
        return self._index_type

    @property
    def index_type_text(self) -> str:
        """获取指数类型文本"""
        return '疲劳指数' if self._index_type == self.INDEX_TYPE_FATIGUE else '压力指数'

    @property
    def count(self) -> int:
        """数据点数"""
        return len(self._values)

    @property
    def min_value(self) -> int:
        """最小值"""
        return min(self._values) if self._values else 0

    @property
    def max_value(self) -> int:
        """最大值"""
        return max(self._values) if self._values else 0

    @property
    def avg_value(self) -> float:
        """平均值"""
        return sum(self._values) / len(self._values) if self._values else 0.0

    @property
    def first_value(self) -> int:
        """第一个值"""
        return self._values[0] if self._values else 0

    @property
    def last_value(self) -> int:
        """最后一个值"""
        return self._values[-1] if self._values else 0

    @property
    def start_ts(self) -> int:
        """起始时间戳"""
        return self._timestamps[0] if self._timestamps else 0

    @property
    def end_ts(self) -> int:
        """结束时间戳"""
        return self._timestamps[-1] if self._timestamps else 0

    @property
    def start_datetime(self) -> str:
        """起始时间"""
        return self._util.ts_to_datetime(self.start_ts)

    @property
    def end_datetime(self) -> str:
        """结束时间"""
        return self._util.ts_to_datetime(self.end_ts)

    def show_info(self) -> str:
        """生成指数摘要文本"""
        if not self._values:
            return f"【{self.index_type_text}】无数据"

        lines = [f"【{self.index_type_text}结果】"]
        lines.append(f"数据点数: {self.count}")
        lines.append(f"时间范围: {self.start_datetime} ~ {self.end_datetime}")
        lines.append(f"最小值: {self.min_value} | 最大值: {self.max_value} | 平均值: {self.avg_value:.2f}")
        lines.append("")
        lines.append("详细数据:")
        for i, (val, ts) in enumerate(zip(self._values, self._timestamps)):
            lines.append(f"  点{i + 1}: {self._util.ts_to_datetime(ts)} -> {val}")
        return "\n".join(lines)

    def __len__(self) -> int:
        return len(self._values)

    def __getitem__(self, index):
        return (self._values[index], self._timestamps[index])

    def __iter__(self):
        return iter(zip(self._values, self._timestamps))

    def __repr__(self) -> str:
        return (f"FatiguePressureData(type={self._index_type}, count={len(self._values)}, "
                f"min={self.min_value}, max={self.max_value}, avg={self.avg_value:.2f})")
