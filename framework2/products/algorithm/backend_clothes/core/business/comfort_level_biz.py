# -*- coding: utf-8 -*-
"""
舒适度业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class ComfortLevelBusiness:
    """舒适度业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def get_comfort_level(self, username: str) -> int:
        """获取舒适度等级"""
        return 3
    
    def get_comfort_level_by_humi(self, humi: int) -> int:
        """通过出汗量获取舒适度等级"""
        return 3
