from typing import Dict, List, Tuple

from .logger import Logger


class PressureIndexUtil(Logger):
    """压力指数校验工具：结合环境量偏离舒适区间程度，校验压力指数单调性"""

    # 默认舒适区间（温度 ℃ / 湿度 %）
    COMFORT_TEMP_LOW = 25
    COMFORT_TEMP_HIGH = 36
    COMFORT_HUMI_LOW = 30
    COMFORT_HUMI_HIGH = 70

    def __init__(self):
        super().__init__(log_file="logs/pressure_util.log", log_level="DEBUG")
        self.log_info("PressureIndexUtil initialized")

    @staticmethod
    def calculate_deviation(value: float, comfort_low: float, comfort_high: float) -> float:
        """计算环境值偏离舒适区间的程度：区间内为 0，区间外取偏离量"""
        if value < comfort_low:
            return comfort_low - value
        if value > comfort_high:
            return value - comfort_high
        return 0

    def validate_monotonicity(self, pressure_values: List[float],
                              deviations: List[float],
                              tolerance: float = 0.05) -> Tuple[bool, List[Dict]]:
        """
        校验压力指数随环境偏离值变化的单调性：
          规则1：偏离值增加时，压力指数不应减少（容忍度内波动除外）
          规则2：偏离值不变时，压力指数不应大幅波动（容忍度 2 倍）
        """
        violations = []
        for i in range(1, len(pressure_values)):
            pressure_diff = pressure_values[i] - pressure_values[i - 1]
            deviation_diff = deviations[i] - deviations[i - 1]

            if deviation_diff > 0 and pressure_diff < -tolerance:
                violations.append({
                    "segment": i,
                    "pressure_diff": pressure_diff,
                    "deviation_diff": deviation_diff,
                    "rule": "压力指数在偏离值增加时减少",
                })
            elif deviation_diff == 0 and abs(pressure_diff) > tolerance * 2:
                violations.append({
                    "segment": i,
                    "pressure_diff": pressure_diff,
                    "deviation_diff": deviation_diff,
                    "rule": "压力指数在偏离值不变时大幅波动",
                })

        return len(violations) == 0, violations

    def assert_monotonic(self, pressure_values: List[float],
                         deviations: List[float],
                         tolerance: float = 0.05):
        """断言压力指数单调性，不通过则抛出 AssertionError"""
        if len(pressure_values) < 2:
            self.log_warning("压力指数序列不足 2 个观测段，无法判断单调性")
            return True

        passed, violations = self.validate_monotonicity(pressure_values, deviations, tolerance)
        if not passed:
            details = "; ".join(
                f"段{v['segment']}: {v['rule']}, 压力diff={v['pressure_diff']:.4f}, 偏离diff={v['deviation_diff']:.2f}"
                for v in violations
            )
            raise AssertionError(f"压力指数单调性校验失败，违规: {details}")

        self.log_info(f"压力指数单调性校验通过: {pressure_values}")
        return True
