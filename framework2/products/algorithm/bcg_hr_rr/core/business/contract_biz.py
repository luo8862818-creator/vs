# -*- coding: utf-8 -*-
"""
API 契约测试业务类

把旧版逐 API 的契约级测试（版本号 / 设备类型往返 / 增益往返 / 数据传入返回码 /
初始化 / 空数据返回值）按新版"单入口业务方法"架构固化，供 conftest.py 的 YAML
步骤分发器调用。每个方法内部完成"加载 DLL → (按需 init) → 执行契约动作 → 返回结构化结果"，
不在业务层做断言（断言交给 conftest 的 assert_* 分支）。

对应旧版测试文件：
  - test_vs_getBcgVersion.py   -> get_version
  - test_device_type.py        -> get_default_device_type / set_and_get_device_type
  - test_gain.py               -> get_default_hr_gain / get_default_resp_gain
                                  / set_and_get_hr_gain / set_and_get_resp_gain
  - test_setHeartRateDate.py   -> set_heart_data_value
  - test_setRespRateData.py    -> set_resp_data_value
  - test_error_codes.py        -> set_heart_data_value / set_resp_data_value 的非法输入分支
  - test_initBcgAlg.py         -> init_alg
  - test_get_results.py        -> get_empty_results
  - test_signal_quality.py    -> get_empty_results 中的 quality 字段
"""
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger


def _normalize_float(v):
    """把 YAML 里可能写成字符串的 nan/inf 还原成 float，其余原样返回。"""
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("nan", ".nan"):
            return float("nan")
        if s in ("inf", ".inf", "infinity"):
            return float("inf")
        if s in ("-inf", "-.inf", "-infinity"):
            return float("-inf")
    return v


class ContractBusiness(Logger):
    """API 契约测试业务：参数往返、返回码、默认值等不依赖完整数据文件的接口级校验。"""

    def __init__(self, alg):
        super().__init__(log_file="logs/contract_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg

    # ==================== 1.1.1 版本号 ====================
    def get_version(self):
        """获取算法版本号，返回 {"version": str, "ret": int}。"""
        ver_str, ret = self.alg.vs_getBcgVersionAPI()
        self.log_info(f"获取版本号: version={ver_str!r}, ret={ret}")
        return {"version": ver_str, "ret": ret}

    # ==================== 1.1.6 / 1.1.15 设备类型 ====================
    def get_default_device_type(self):
        """未初始化算法时读取的默认设备类型（实测默认 0=圆凳）。返回 int。"""
        val = self.alg.getBcgAlgDeviceTypeAPI()
        self.log_info(f"默认设备类型: {val}")
        return val

    def set_and_get_device_type(self, value, baseline=None):
        """
        设置设备类型后立刻读回，校验往返一致性与非法值容错。
        :param value: 要设置的设备类型
        :param baseline: 可选，先设置一个合法基线值再设置 value（用于非法值"读回保持"校验）
        :return: {"set_ret": int, "get_val": int}
        """
        self.alg.initBcgAlgAPI()
        if baseline is not None:
            self.alg.setBcgAlgDeviceTypeAPI(baseline)
        set_ret = self.alg.setBcgAlgDeviceTypeAPI(value)
        get_val = self.alg.getBcgAlgDeviceTypeAPI()
        self.log_info(f"设备类型 value={value}, baseline={baseline}: set_ret={set_ret}, get_val={get_val}")
        return {"set_ret": set_ret, "get_val": get_val}

    # ==================== 1.1.4 / 1.1.5 / 1.1.12 / 1.1.13 增益档位 ====================
    def get_default_hr_gain(self):
        val = self.alg.getHrAlgGainAPI()
        self.log_info(f"默认心率增益: {val}")
        return val

    def get_default_resp_gain(self):
        val = self.alg.getRespAlgGainAPI()
        self.log_info(f"默认呼吸增益: {val}")
        return val

    def set_and_get_hr_gain(self, value, baseline=None):
        self.alg.initBcgAlgAPI()
        if baseline is not None:
            self.alg.setHrAlgGainAPI(baseline)
        set_ret = self.alg.setHrAlgGainAPI(value)
        get_val = self.alg.getHrAlgGainAPI()
        self.log_info(f"心率增益 value={value}, baseline={baseline}: set_ret={set_ret}, get_val={get_val}")
        return {"set_ret": set_ret, "get_val": get_val}

    def set_and_get_resp_gain(self, value, baseline=None):
        self.alg.initBcgAlgAPI()
        if baseline is not None:
            self.alg.setRespAlgGainAPI(baseline)
        set_ret = self.alg.setRespAlgGainAPI(value)
        get_val = self.alg.getRespAlgGainAPI()
        self.log_info(f"呼吸增益 value={value}, baseline={baseline}: set_ret={set_ret}, get_val={get_val}")
        return {"set_ret": set_ret, "get_val": get_val}

    # ==================== 1.1.2 / 1.1.3 数据传入返回码 ====================
    def set_heart_data_value(self, value):
        """单帧心率 BCG 数据传入，返回 DLL 原始返回码（0 成功 / -1 NaN / -2 Inf / -3 负值越界 / -4 超大）。"""
        self.alg.initBcgAlgAPI()
        ret = self.alg.setHeartRateDataAPI(_normalize_float(value))
        self.log_info(f"setHeartRateData value={value!r}: ret={ret}")
        return ret

    def set_resp_data_value(self, value):
        """单帧呼吸 BCG 数据传入，返回 DLL 原始返回码。"""
        self.alg.initBcgAlgAPI()
        ret = self.alg.setRespRateDataAPI(_normalize_float(value))
        self.log_info(f"setRespRateData value={value!r}: ret={ret}")
        return ret

    def set_raw_bcg_value(self, value):
        """单帧原始 BCG 数据传入（1.1.20），返回 DLL 原始返回码。"""
        self.alg.initBcgAlgAPI()
        ret = self.alg.setRawBcgData(_normalize_float(value))
        self.log_info(f"setRawBcgData value={value!r}: ret={ret}")
        return ret

    # ==================== 1.1.7 初始化 ====================
    def init_alg(self, times=1):
        """重复初始化 times 次，校验每次返回 0。返回 {"rets": [...], "all_zero": bool}。"""
        self.alg.initBcgAlgAPI()  # 先落到已知状态
        rets = [self.alg.initBcgAlgAPI() for _ in range(times)]
        all_zero = all(r == 0 for r in rets)
        self.log_info(f"重复初始化 {times} 次: rets={rets}, all_zero={all_zero}")
        return {"rets": rets, "all_zero": all_zero}

    # ==================== 空数据查询返回值 ====================
    def get_empty_results(self):
        """初始化后不注入任何数据，直接读取各 get 接口，记录空数据下的返回值。"""
        self.alg.initBcgAlgAPI()
        result = {
            "heart_rate": self.alg.getHearRateAPI(),
            "resp_rate": self.alg.getRespRateAPI(),
            "quality": self.alg.getBcgQualityAPI(),
            "bcg_status": self.alg.getBcgStatusAPI(),
            "resp_status": self.alg.getRespStatusAPI(),
            "sleep_stage": self.alg.getSleepStageAPI(),
        }
        self.log_info(f"空数据查询结果: {result}")
        return result
