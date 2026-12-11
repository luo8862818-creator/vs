# -*- coding: utf-8 -*-
"""BCG HRV 加密核心包。

交付形态：__init__.py + realtime.pyd + hrv_lib.pyd（Cython 编译，源码不出包）。
构建：python build.py pyd [--release]
"""
from .realtime import BCGRealtime, analyze_segment

__all__ = ["BCGRealtime", "analyze_segment"]
