from ctypes import Structure, c_int, c_uint32
from enum import IntEnum


class SleepStage(IntEnum):
    """睡眠阶段枚举"""
    AWAKE = 0   # 清醒
    REM = 1     # 快速眼动
    LIGHT = 2   # 浅睡
    DEEP = 3    # 深睡


class SleepStageInfo(Structure):
    """睡眠阶段信息结构体（与 DLL 内存布局一致）"""
    _fields_ = [
        ("stage", c_int),           # 睡眠阶段
        ("start_ts", c_uint32),     # 开始时间戳（打包格式）
        ("stop_ts", c_uint32)       # 结束时间戳（打包格式）
    ]

    def get_stage_name(self):
        """获取睡眠阶段名称"""
        try:
            return SleepStage(self.stage).name
        except ValueError:
            return f"Unknown({self.stage})"

    def __str__(self):
        return (f"SleepStageInfo(stage={self.get_stage_name()}, "
                f"start_ts={self.start_ts}, stop_ts={self.stop_ts})")


class SleepStageReport:
    """
    睡眠阶段识别结果模型：
    持有合并后的阶段序列，并统计 REM / 浅睡 / 深睡的时长与占比
    """

    def __init__(self, stage_list):
        self.stage_list = stage_list or []

    def get_stage_text(self, stage_code):
        """状态码 -> 中文描述"""
        stage_map = {
            0: '清醒',
            1: '快速眼动',
            2: '浅睡',
            3: '深睡'
        }
        return stage_map.get(stage_code, '未知阶段')

    def _sleep_index_range(self):
        """剔除首尾清醒段，返回有效睡眠区间下标 [start, end]"""
        total = len(self.stage_list)
        if total == 0:
            return 0, -1
        start = 0
        end = total - 1
        while start < total and self.stage_list[start].stage == SleepStage.AWAKE:
            start += 1
        while end >= 0 and self.stage_list[end].stage == SleepStage.AWAKE:
            end -= 1
        return start, end

    def stat_durations(self):
        """统计各睡眠阶段时长（秒，打包时间戳差值）"""
        rem = light = deep = 0
        start, end = self._sleep_index_range()
        for item in self.stage_list[start:end + 1]:
            duration = item.stop_ts - item.start_ts
            if item.stage == SleepStage.REM:
                rem += duration
            elif item.stage == SleepStage.LIGHT:
                light += duration
            elif item.stage == SleepStage.DEEP:
                deep += duration
        return {"REM": rem, "LIGHT": light, "DEEP": deep}

    def stat_ratios(self):
        """统计各睡眠阶段占比（%），返回 0~100"""
        durations = self.stat_durations()
        total = sum(durations.values()) + 1e-5
        return {
            "REM": durations["REM"] / total * 100,
            "LIGHT": durations["LIGHT"] / total * 100,
            "DEEP": durations["DEEP"] / total * 100,
        }

    def __repr__(self):
        total = len(self.stage_list)
        if total == 0:
            return "睡眠阶段列表为空"

        lines = [f"stage_list共{total}项"]
        ratios = self.stat_ratios()
        for code in range(4):
            text = self.get_stage_text(code)
            lines.append(f"    {text}占比{ratios.get(SleepStage(code).name, 0):.2f}%")

        return "\n".join(lines)
