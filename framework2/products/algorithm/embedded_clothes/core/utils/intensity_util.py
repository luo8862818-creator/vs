from .logger import Logger


class IntensityUtil(Logger):
    def __init__(self):
        super().__init__(log_file="logs/intensity_util.log", log_level="DEBUG")
        self.log_info("IntensityUtil initialized")
        
        
    def assert_realtime_intensity_trend(self, intensity: list):
        """
        断言实时运动强度上升趋势
        
        param: intensity 实时运动强度列表值
        """
        if all(intensity[i] >= intensity[i-1] for i in range(1, len(intensity))):
            self.log_debug(f"断言运动强度增加: {intensity}")
            return True
        else:
            self.log_error(f"断言运动强度增加失败: {intensity}")
            return False
        
    def _segment_means(self, intensity: list):
        """取首段和尾段（各占列表长度的1/3）的均值，用于判断整体趋势。"""
        size = len(intensity) // 3
        if size == 0:
            return None, None
        return sum(intensity[:size]) / size, sum(intensity[-size:]) / size

    def assert_realtime_intensity_rise_trend(self, intensity: list):
        """
        断言实时运动强度整体呈上升趋势（对比首尾片段均值）

        param: intensity 实时运动强度列表值
        """
        head, tail = self._segment_means(intensity)
        if head is not None and tail > head:
            self.log_debug(f"断言运动强度整体上升: 首段均值={head:.2f}, 尾段均值={tail:.2f}")
            return True
        self.log_error(f"断言运动强度整体上升失败: 首段均值={head}, 尾段均值={tail}")
        return False

    def assert_realtime_intensity_down_trend(self, intensity: list):
        """
        断言实时运动强度整体呈下降趋势（对比首尾片段均值）

        param: intensity 实时运动强度列表值
        """
        head, tail = self._segment_means(intensity)
        if head is not None and tail < head:
            self.log_debug(f"断言运动强度整体下降: 首段均值={head:.2f}, 尾段均值={tail:.2f}")
            return True
        self.log_error(f"断言运动强度整体下降失败: 首段均值={head}, 尾段均值={tail}")
        return False

    def assert_realtime_intensity_zero_exist(self, intensity: list):
        """
        断言实时运动强度列表中是否存在0值
        
        param: intensity 实时运动强度列表值
        """
        if 0 in intensity:
            self.log_debug(f"断言运动强度列表中存在0值，捕获到安静状态: {intensity}")
            return True
        else:
            self.log_error(f"断言实时运动强度列表中不存在0值，未捕获到安静状态: {intensity}")
            return False
        
    def assert_intensity_range(self, intensity: int):
        """
        断言运动强度值范围是否在0-100之间
        
        param: intensity 运动强度值
        """
        if 0 <= intensity <= 100:
            self.log_debug(f"断言运动强度值范围在0-100之间: {intensity}")
            return True
        else:
            self.log_error(f"断言运动强度值范围不在0-100之间: {intensity}")
            return False
