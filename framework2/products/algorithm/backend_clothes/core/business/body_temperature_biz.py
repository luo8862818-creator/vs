# -*- coding: utf-8 -*-
"""
体温业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class TemperatureBusiness:
    """体温业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_temp(self, username: str) -> float:
        """获取当前体温"""
        return 36.5
    
    def get_temp_by_ts(self, username: str, ts: int) -> float:
        """获取指定时间体温"""
        return 36.5
    
    def get_temp_history(self, username: str) -> float:
        """获取历史体温缓存"""
        return 36.5
