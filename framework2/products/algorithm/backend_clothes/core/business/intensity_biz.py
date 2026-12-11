# -*- coding: utf-8 -*-
"""
强度业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class IntensityBusiness:
    """强度业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_intensity(self, sr: int, path: str) -> int:
        """获取运动强度"""
        return 0
    
    def get_intensity_by_ts(self, username: str, ts: int) -> int:
        """获取指定时间运动强度"""
        return 0
    
    def get_intensity_history(self, username: str) -> int:
        """获取历史运动强度缓存"""
        return 0
