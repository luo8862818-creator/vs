# -*- coding: utf-8 -*-
"""
卡路里业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class CalorieBusiness:
    """卡路里业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_calorie(self, username: str) -> int:
        """获取当前卡路里消耗"""
        return 0
    
    def get_calorie_by_ts(self, username: str, ts: int) -> int:
        """获取指定时间卡路里消耗"""
        return 0
    
    def get_calorie_history(self, username: str) -> int:
        """获取历史卡路里缓存"""
        return 0
