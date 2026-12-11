# -*- coding: utf-8 -*-
"""
步数业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class StepsBusiness:
    """步数业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_steps(self, sr: int, path: str) -> int:
        """获取运动步数"""
        return 0
    
    def get_steps_by_ts(self, username: str, ts: int) -> int:
        """获取指定时间步数"""
        return 0
    
    def get_steps_history(self, username: str) -> int:
        """获取历史步数缓存"""
        return 0
