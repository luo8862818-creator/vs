# -*- coding: utf-8 -*-
"""
运动状态业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class StatusBusiness:
    """运动状态业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_status(self, sr: int, path: str, level: int = 5, is_fall: bool = False):
        """获取运动姿态状态"""
        return {"status": 0, "is_fall": is_fall}
    
    def get_lie_status(self, sr: int, path: str, level: int = 5):
        """获取躺姿状态"""
        return {"status": 0}
    
    def get_status_by_ts(self, username: str, ts: int) -> int:
        """获取指定时间运动状态"""
        return 0
    
    def get_status_history(self, username: str) -> int:
        """获取历史运动状态缓存"""
        return 0
