# -*- coding: utf-8 -*-
"""
湿度业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class HumidityBusiness:
    """湿度业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_humi(self, username: str) -> int:
        """获取当前湿度"""
        return 50
    
    def get_humi_by_ts(self, username: str, ts: int) -> int:
        """获取指定时间湿度"""
        return 50
    
    def get_humi_history(self, username: str) -> int:
        """获取历史湿度缓存"""
        return 50
    
    def get_sweat(self, username: str) -> int:
        """获取出汗量"""
        return 50
