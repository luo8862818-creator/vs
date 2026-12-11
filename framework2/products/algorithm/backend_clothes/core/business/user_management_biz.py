# -*- coding: utf-8 -*-
"""
用户管理业务类
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.api.vs_dll_api import VSAlgorithmApi


class ClothDetectionBusiness:
    """衣物检测业务操作类"""
    
    def __init__(self, alg: 'VSAlgorithmApi'):
        self.alg = alg
    
    def bind_cloth_num(self, username: str, cloth_num: int) -> int:
        """绑定衣服数量"""
        return self.alg.vsCalorieBindClothNumAPI(username, cloth_num)
