# -*- coding: utf-8 -*-
"""标量返回数据类：IntResponse / FloatResponse / StringResponse 友好封装。"""
from __future__ import annotations


class IntData:
    """IntResponse 友好封装。

    本服务业务错误不抛 gRPC 异常，而用 value 负值返回码表示（见 core/api/enums.py）。
    """

    def __init__(self, reply):
        self.value = int(reply.value)

    @property
    def ok(self) -> bool:
        return self.value >= 0

    def __repr__(self) -> str:
        return "IntData(value=%d)" % self.value


class FloatData:
    """FloatResponse 友好封装。无数据/错误时按约定返回 -1.0。"""

    def __init__(self, reply):
        self.value = float(reply.value)

    def __repr__(self) -> str:
        return "FloatData(value=%.3f)" % self.value


class StringData:
    """StringResponse 友好封装。"""

    def __init__(self, reply):
        self.value = str(reply.value)

    def __repr__(self) -> str:
        return "StringData(value=%r)" % self.value
