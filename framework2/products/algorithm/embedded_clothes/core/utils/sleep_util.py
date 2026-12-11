import pathlib

from .logger import Logger


class SleepStageUtil(Logger):
    """睡眠阶段统计与参考数据比对工具"""

    # Apple 参考分期标签 -> 内部阶段键
    _APPLE_STAGE_MAP = {
        "AsleepREM": "REM",
        "AsleepCore": "LIGHT",
        "AsleepDeep": "DEEP",
    }

    def __init__(self):
        super().__init__(log_file="logs/sleep_util.log", log_level="DEBUG")
        self.log_info("SleepStageUtil initialized")

    @classmethod
    def parse_apple_reference(cls, filepath: str) -> dict:
        """
        解析 Apple 手表睡眠参考文件（格式: 开始时间戳,结束时间戳,分期标签）
        return: {"REM": 占比%, "LIGHT": 占比%, "DEEP": 占比%}
        """
        rem = light = deep = 0
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) < 3:
                    continue
                start_ts, end_ts = int(parts[0]), int(parts[1])
                stage_key = cls._APPLE_STAGE_MAP.get(parts[2])
                if stage_key == "REM":
                    rem += end_ts - start_ts
                elif stage_key == "LIGHT":
                    light += end_ts - start_ts
                elif stage_key == "DEEP":
                    deep += end_ts - start_ts

        total = rem + light + deep + 1e-5
        return {
            "REM": rem / total * 100,
            "LIGHT": light / total * 100,
            "DEEP": deep / total * 100,
        }

    def assert_ratio_close(self, alg_ratios: dict, ref_ratios: dict, max_error: float = 20.0):
        """
        断言各睡眠阶段占比与参考值的绝对误差不超过 max_error（百分比）
        """
        errors = {}
        for key in ("REM", "LIGHT", "DEEP"):
            diff = abs(alg_ratios.get(key, 0) - ref_ratios.get(key, 0))
            errors[key] = diff
            if diff >= max_error:
                raise AssertionError(
                    f"{key} 占比误差 {diff:.2f}% ≥ 阈值 {max_error}%"
                )
        self.log_info(f"睡眠占比误差均在 {max_error}% 内: "
                      + ", ".join(f"{k}={v:.2f}%" for k, v in errors.items()))
        return True
