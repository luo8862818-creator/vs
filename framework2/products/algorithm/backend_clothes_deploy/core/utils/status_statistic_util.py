# -*- coding: utf-8 -*-
"""状态统计领域工具与断言。"""
from __future__ import annotations

from core.utils.logger import Logger


class StatusStatisticAssert(Logger):
    def __init__(self):
        super().__init__(log_file="logs/status_assert.log", log_mode="simple")

    def assert_sorted(self, info):
        sts = [i.st for i in info.items]
        assert sts == sorted(sts), "GetStatusInfo 未按 st 升序：%s" % sts
        self.log_info("状态统计排序通过：%d 段" % len(info.items))

    def assert_status_sequence(self, info, expected: list):
        """断言返回的 status 序列等于 expected。"""
        actual = info.st_list
        assert actual == expected, \
            "状态序列期望 %s，实际 %s" % (expected, actual)
        self.log_info("状态序列通过：%s" % actual)
