# -*- coding: utf-8 -*-
"""BCG HRV 加密核心包。

交付形态：__init__.py + *.pyd / *.so（Cython 编译，源码不出包）。
构建：python build.py ext [--release]
"""
from .realtime import BCGRealtime, analyze_segment
from ._version import BUILD_TIME, DESCRIPTION, __version__

__all__ = ["BCGRealtime", "analyze_segment",
           "__version__", "BUILD_TIME", "DESCRIPTION"]
