# -*- coding: utf-8 -*-
"""
底层ctypes极简封装，不做参数校验、不捕获/抛出业务异常
严格对齐 BCG算法接口文档说明20261008.docx 原生DLL导出函数名
"""
import ctypes
from ctypes import cdll, c_char_p, c_int, c_longlong, c_float, POINTER, byref
from typing import List
from core.api.dll_structs import ConfigCode
from core.api import dll_config

# 类型别名
C_STR = c_char_p
C_INT = c_int
C_LL = c_longlong
C_FLOAT = c_float
FTR_PRECISION = ConfigCode.FTR_PRECISION

class VSAlgorithmApi:
    def __init__(self, dll_path: str = None):
        self.dll_path = dll_path or dll_config.get_dll_path()
        self.dll = None
        self._missing_funcs = []
        self._initialize()

        from core.business import HeartRateBusiness, RespirationBiz, HRVBusiness, SleepStageBusiness, BcgStatusBiz, ContractBusiness
        self.use_heart_rate = HeartRateBusiness(self)
        self.use_respiration = RespirationBiz(self)
        self.use_hrv = HRVBusiness(self)
        self.use_sleep_stage = SleepStageBusiness(self)
        self.use_bcg_status = BcgStatusBiz(self)
        self.use_contract = ContractBusiness(self)
       

    def _initialize(self):
        self.dll = cdll.LoadLibrary(self.dll_path)
        self._register_all_funcs()
        if self._missing_funcs:
            print(f"缺失DLL函数: {self._missing_funcs}")

    def _register_func(self, dll, func_name, argtypes=None, restype=None):
        try:
            func = getattr(dll, func_name)
            if argtypes:
                func.argtypes = argtypes
            if restype:
                func.restype = restype
            return True
        except AttributeError:
            if func_name not in self._missing_funcs:
                self._missing_funcs.append(func_name)
            return False

    def _register_all_funcs(self):
        dll = self.dll
        # =====================  1.1.1 ~ 1.1.15 =====================
        
        # 1.1.1获取算法版本号
        self._register_func(dll, "vs_getBcgVersionAPI", [C_STR,C_INT], C_INT)
        
        # 1.1.2心率BCG数据传入
        self._register_func(dll, "setHeartRateDataAPI", [FTR_PRECISION], C_INT)
        
        # 1.1.3呼吸BCG数据传入
        self._register_func(dll, "setRespRateDataAPI", [FTR_PRECISION], C_INT)
        
        # 1.1.4心率BCG增益挡位传入
        self._register_func(dll, "setHrAlgGainAPI", [C_INT], C_INT)
        
        # 1.1.5呼吸BCG增益挡位传入
        self._register_func(dll, "setRespAlgGainAPI", [C_INT], C_INT)
        
        # 1.1.6设备类型值传入
        self._register_func(dll, "setBcgAlgDeviceTypeAPI", [C_INT], C_INT)
        
        # 1.1.7算法初始化
        self._register_func(dll, "initBcgAlgAPI", [], C_INT)
        
        # 1.1.8获取心率BCG算法计算的活动状态
        self._register_func(dll, "getBcgStatusAPI", [], C_INT)
        
        # 1.1.9获取呼吸BCG算法计算的活动状态
        self._register_func(dll, "getRespStatusAPI", [], C_INT)
        
        # 1.1.10获取心率计算结果
        self._register_func(dll, "getHearRateAPI", [], FTR_PRECISION)
        
        # 1.1.11获取呼吸计算结果
        self._register_func(dll, "getRespRateAPI", [], C_INT)
        
        # 1.1.12获取心率BCG数据增益挡位
        self._register_func(dll, "getHrAlgGainAPI", [], C_INT)

        # 1.1.13获取呼吸BCG数据增益挡位
        self._register_func(dll, "getRespAlgGainAPI", [], C_INT)
        
        # 1.1.14获取当前心率BCG数据的信号质量值
        self._register_func(dll, "getBcgQualityAPI", [], FTR_PRECISION)
        
        # 1.1.15获取设备类型值
        self._register_func(dll, "getBcgAlgDeviceTypeAPI", [], C_INT)
        
        # 设置参数值(文档配置参数项)
        self._register_func(dll, "setBcgAlgParamsAPI", [C_INT, C_FLOAT], C_INT)

        # 1.1.16获取HRV计算结果
        self._register_func(dll, "getBcgHrvResultAPI", [POINTER(FTR_PRECISION)], C_INT)

        # 1.1.17获取睡眠分期结果
        self._register_func(dll, "getSleepStageAPI", [], C_INT)

        # 1.1.18获取收缩压计算结果
        self._register_func(dll, "getBpAlgSbpAPI", [], C_INT)

        # 1.1.19获取舒张压计算结果
        self._register_func(dll, "getBpAlgDbpAPI", [], C_INT)

        # 1.1.20用于判断运动状态的数据传入
        self._register_func(dll, "setRawBcgData", [FTR_PRECISION], C_INT)
       
    # 基础字符串转换，仅做编码，无校验抛错
    def _to_cstr(self, s: str):
        return s.encode("utf-8") if s else None

    def _from_cstr(self, cstr):
        return cstr.decode("utf-8") if cstr else ""

    # ==================== 获取接口 ====================
    def vs_getBcgVersionAPI(self):
        buf = ctypes.create_string_buffer(20)
        # 原代码错误 self.m_alg → 修改为 self.dll
        ret = self.dll.vs_getBcgVersionAPI(buf, len(buf))
        if ret == 0:
            try:
                ver_str = buf.value.decode("utf‑8")
            except UnicodeDecodeError:
                ver_str = repr(buf.value)
        else:
            ver_str = f"err_code:{ret}"
        return ver_str, ret


    def setHeartRateDataAPI(self, x: FTR_PRECISION) -> int:
        return self.dll.setHeartRateDataAPI(x)

    def setRespRateDataAPI(self, x: FTR_PRECISION) -> int:
        return self.dll.setRespRateDataAPI(x)

    def setHrAlgGainAPI(self, val: int) -> int:
        return self.dll.setHrAlgGainAPI(val)

    def setRespAlgGainAPI(self, val: int) -> int:
        return self.dll.setRespAlgGainAPI(val)

    def setBcgAlgDeviceTypeAPI(self, new_device_type: int) -> int:
        return self.dll.setBcgAlgDeviceTypeAPI(new_device_type)

    def initBcgAlgAPI(self) -> int:
        return self.dll.initBcgAlgAPI()

    def getBcgStatusAPI(self) -> int:
        return self.dll.getBcgStatusAPI()

    def getRespStatusAPI(self) -> int:
        return self.dll.getRespStatusAPI()

    def getHearRateAPI(self) -> FTR_PRECISION:
        return self.dll.getHearRateAPI()

    def getRespRateAPI(self) -> int:
        return self.dll.getRespRateAPI()

    def getHrAlgGainAPI(self) -> int:
        return self.dll.getHrAlgGainAPI()

    def getRespAlgGainAPI(self) -> int:
        return self.dll.getRespAlgGainAPI()

    def getBcgQualityAPI(self) -> FTR_PRECISION:
        return self.dll.getBcgQualityAPI()

    def getBcgAlgDeviceTypeAPI(self) -> int:
        return self.dll.getBcgAlgDeviceTypeAPI()
    
    def setBcgAlgParamsAPI(self, code : int, val : FTR_PRECISION) -> int:
        return self.dll.setBcgAlgParamsAPI(code, val)

    # ==================== 1.1.16 ~ 1.1.19 新增接口 ====================
    def getBcgHrvResultAPI(self, hrv_result) -> int:
        """获取HRV计算结果
        hrv_result: POINTER(FTR_PRECISION), 外部分配的float数组指针, 长度>=8
        返回值: 8=已复制一组新HRV结果, 0=无新有效结果, -1=输出指针为空
        """
        return self.dll.getBcgHrvResultAPI(hrv_result)

    def getSleepStageAPI(self) -> int:
        """获取睡眠分期结果
        返回值: 1-清醒, 2-REM, 3-浅睡, 4-深睡
        """
        return self.dll.getSleepStageAPI()

    def getBpAlgSbpAPI(self) -> int:
        """获取收缩压计算结果
        返回值: int型收缩压; 无有效结果或功能未启用时返回255
        """
        return self.dll.getBpAlgSbpAPI()

    def getBpAlgDbpAPI(self) -> int:
        """获取舒张压计算结果
        返回值: int型舒张压; 无有效结果或功能未启用时返回255
        """
        return self.dll.getBpAlgDbpAPI()

    # ==================== 1.1.20 新增接口 ====================
    def setRawBcgData(self, raw_bcg: FTR_PRECISION) -> int:
        """用于判断运动状态的数据传入
        raw_bcg: 未经分离、未经软件增益缩放的硬件原始BCG数据
        返回值: 0-输入成功, -1-输入为NaN, -2-输入为无穷值, -3-输入超出0~16383, -4-输入值异常大
        """
        return self.dll.setRawBcgData(raw_bcg)