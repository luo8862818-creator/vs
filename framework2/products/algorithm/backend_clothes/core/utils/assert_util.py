from .logger import Logger


class AssertUtil(Logger):
    def __init__(self):
        super().__init__(log_file="logs/assert_util.log", log_level="DEBUG", log_mode="simple")
        self.log_info("AssertUtil initialized")

    def assert_eq(self, actual, expect):
        assert actual == expect, f"预期: {expect}, 实际: {actual}"
        self.log_info(f"断言通过: {actual} == {expect}")

    def assert_ge(self, actual, expect):
        assert actual >= expect, f"预期>={expect}, 实际: {actual}"
        self.log_info(f"断言通过: {actual} >= {expect}")

    def assert_le(self, actual, expect):
        assert actual <= expect, f"预期<={expect}, 实际: {actual}"
        self.log_info(f"断言通过: {actual} <= {expect}")

    def assert_in(self, actual, expect_list):
        assert actual in expect_list, f"预期在 {expect_list}, 实际: {actual}"
        self.log_info(f"断言通过: {actual} in {expect_list}")

    def assert_not_empty(self, actual, name="值"):
        """断言值不为空"""
        assert actual is not None and actual != "", f"{name}为空: {actual}"
        self.log_info(f"断言通过: {name} 不为空")