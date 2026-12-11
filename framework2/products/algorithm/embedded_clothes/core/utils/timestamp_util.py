import time
from .logger import Logger

# 算法内部时间戳基准年份（打包格式中年份相对该年偏移）
BASE_YEAR = 2025


class TimestampUtil(Logger):
    """
    算法内部打包时间戳与 Unix 时间戳互转工具

    打包位域（uint32）：
      bit31 标志位 | bit26~30 年份偏移 | bit22~25 月份 | bit17~21 日期
      | bit12~16 小时 | bit6~11 分钟 | bit0~5 秒
    """

    def __init__(self):
        super().__init__(log_file="logs/timestamp_util.log", log_level="DEBUG")
        self.log_info("TimestampUtil initialized")

    @staticmethod
    def to_packed_timestamp(unix_ts: int) -> int:
        """Unix 秒级时间戳 -> 算法内部打包时间戳"""
        x = time.localtime(unix_ts)
        return (
            (1 << 31)
            | ((x.tm_year - BASE_YEAR) << 26)
            | (x.tm_mon << 22)
            | (x.tm_mday << 17)
            | (x.tm_hour << 12)
            | (x.tm_min << 6)
            | x.tm_sec
        )

    @staticmethod
    def from_packed_timestamp(packed: int) -> int:
        """算法内部打包时间戳 -> Unix 秒级时间戳"""
        sec = packed & 0x3f
        minute = (packed >> 6) & 0x3f
        hour = (packed >> 12) & 0x1f
        day = (packed >> 17) & 0x1f
        month = (packed >> 22) & 0x0f
        year_offset = (packed >> 26) & 0x1f

        x = time.strptime(
            f"{BASE_YEAR + year_offset}-{month}-{day} {hour}:{minute}:{sec}",
            "%Y-%m-%d %H:%M:%S",
        )
        return round(time.mktime(x))
