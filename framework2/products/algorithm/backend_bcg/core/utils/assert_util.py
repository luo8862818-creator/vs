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