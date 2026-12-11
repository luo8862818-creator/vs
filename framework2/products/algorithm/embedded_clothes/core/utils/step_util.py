from .logger import Logger


class StepUtil(Logger):
    def __init__(self):
        super().__init__(log_file="logs/step_util.log", log_level="DEBUG")
        self.log_info("StepUtil initialized")

    def assert_step(self, actual_step: int, alg_step: int):
        """
        断言运动量是否在误差范围内20%
        当实际步数为0时，使用阈值判断：算法步数应为0
        """
        if actual_step == 0:
            if alg_step != 0:
                raise AssertionError(f"实际步数为0，但算法步数为 {alg_step}，期望为0")
            self.log_info(f"实际步数为0，算法步数为0，断言通过")
            return True
        if alg_step == 0:
            if actual_step != 0:
                raise AssertionError(f"算法步数为0，但实际步数为 {actual_step}，期望为0")
            self.log_info(f"算法步数为0，实际步数为0，断言通过")
            return True
        if abs(actual_step - alg_step) / alg_step > 0.2:
            raise AssertionError(f"运动量 {actual_step} 与算法运动量 {alg_step} 误差超过20%")
        self.log_info(f"运动量 {actual_step} 与算法运动量 {alg_step} 误差在20%范围内")
        return True

    def assert_step_max(self, alg_step: int, max_step: float):
        """
        断言算法步数不超过最大值阈值
        用于静坐办公(≤10步/小时)、开车(坐车)等场景
        """
        if alg_step > max_step:
            raise AssertionError(f"算法步数 {alg_step} 超过阈值 {max_step:.2f}")
        self.log_info(f"算法步数 {alg_step} ≤ 阈值 {max_step:.2f}，断言通过")
        return True