from .logger import Logger


class FatigueIndexUtil(Logger):
    """疲劳指数断言工具"""

    def __init__(self):
        super().__init__(log_file="logs/fatigue_util.log", log_level="DEBUG")
        self.log_info("FatigueIndexUtil initialized")

    def assert_non_decreasing(self, fatigue_values: list, tolerance: float = 0.05):
        """
        断言疲劳指数序列非递减：后一段相对前一段下降幅度不超过容忍度

        param: fatigue_values 各观测段疲劳指数列表  tolerance 允许波动范围
        return: True 通过；否则抛出 AssertionError
        """
        if len(fatigue_values) < 2:
            self.log_warning(f"疲劳指数序列不足 2 个观测段，无法判断单调性: {fatigue_values}")
            return True

        violations = []
        for i in range(1, len(fatigue_values)):
            diff = fatigue_values[i] - fatigue_values[i - 1]
            if diff < -tolerance:
                violations.append({
                    "segment": i,
                    "previous": fatigue_values[i - 1],
                    "current": fatigue_values[i],
                    "diff": diff,
                })

        if violations:
            details = "; ".join(
                f"段{v['segment']}: {v['previous']} -> {v['current']} (diff={v['diff']:.4f})"
                for v in violations
            )
            raise AssertionError(f"疲劳指数违反非递减特性，容忍度 {tolerance}，违规: {details}")

        self.log_info(f"疲劳指数序列非递减校验通过: {fatigue_values}")
        return True
