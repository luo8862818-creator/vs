# -*- coding: utf-8 -*-
"""状态统计数据类（StatusInfoListResponse 友好封装）。"""
from __future__ import annotations

from typing import List


class StatusInfoItem:
    """StatusInfo 单段：0=安静/睡眠，1=活跃。"""

    def __init__(self, s):
        self.st = int(s.st)
        self.ed = int(s.ed)
        self.status = int(s.status)

    def __repr__(self) -> str:
        return "StatusInfoItem([%d,%d] status=%d)" % (self.st, self.ed, self.status)


class StatusInfoListData:
    """状态统计时段列表。"""

    def __init__(self, reply):
        self.items: List[StatusInfoItem] = [
            StatusInfoItem(s) for s in reply.list]

    def __len__(self) -> int:
        return len(self.items)

    @property
    def st_list(self) -> List[int]:
        return [i.status for i in self.items]

    def __repr__(self) -> str:
        return "StatusInfoListData(n=%d statuses=%r)" % (
            len(self.items), self.st_list)
