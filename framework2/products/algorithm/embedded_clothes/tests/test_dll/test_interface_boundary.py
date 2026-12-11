# -*- coding: utf-8 -*-
"""
单接口边界 / 契约校验用例（迁移自旧项目 tests/api/ 下的真实 DLL 用例）

分层定位：
    这里是裸 DLL 接口契约层 tests/test_dll/，校验单接口的返回码、返回类型、
    取值边界与纯计算正确性；真实数据驱动的业务结果断言仍在 tests/test_business/ 的 YAML 中。

口径说明：
    - 全部调用真实 DLL，不使用 mock。
    - 取值范围来源：PDF 接口文档优先；PDF 未给出数值范围的（温度/湿度）沿用旧项目
      config.yaml 的配置阈值。
    - 严格按文档契约断言：范围内 -> 成功码 0，范围外 -> 失败码（<0 / -1）。
    - 实测 v1.2.24 未强制的边界（DLL 缺陷）以 xfail 标注并写明原因，便于后续回归核对。

已知 DLL 缺陷（xfail）：
    1. vs_set_temp 未强制温度上限：>45.5 仍返回 0。
    2. vs_set_sample_rate 未强制采样率下限：<5 仍返回 0（上限 15 已强制）。
    3. vs_set_sleep_params 未强制参数值上限：>65535 仍返回 0（code 与负值已强制）。
"""
import os
import sys
import time
from ctypes import c_char, c_float

import pytest

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, _PROJECT_ROOT)

from core.utils.timestamp_util import TimestampUtil  # noqa: E402

# ------------------------------ 取值范围常量 ------------------------------
# PDF 1.2.7：采样率范围 [5, 15]
SAMPLE_RATE_RANGE = (5.0, 15.0)
# PDF 1.2.13：跌倒灵敏度等级 [0, 10]
LEVEL_RANGE = (0, 10)
# 旧 config.yaml：温度 [0, 45.5]（PDF 未给数值范围）
TEMP_RANGE = (0.0, 45.5)
# 旧 config.yaml：湿度 [0, 100]（PDF 未给数值范围）
HUMI_RANGE = (0, 100)
# 扩展接口：睡眠参数 code 101~105，值 [0, 65535]
SLEEP_PARAM_CODE_RANGE = (101, 105)
SLEEP_PARAM_VALUE_RANGE = (0.0, 65535.0)
# 扩展接口：浅睡眠打包时间戳范围（与旧用例一致）
LIGHT_SLEEP_TS_RANGE = (2151809024, 2671742780)

# 实测确认的 DLL 缺陷说明
XFAIL_TEMP_HIGH = "DLL 未强制温度上限：高于 45.5 仍返回 0（文档：范围外应 <0）"
XFAIL_SR_LOW = "DLL 未强制采样率下限：低于 5 仍返回 0（文档：范围外应 -1）"
XFAIL_PARAM_VALUE_HIGH = "DLL 未强制睡眠参数值上限：大于 65535 仍返回 0"


# ============================ 1.2.1 获取版本号 ============================
class TestGetVersionContract:
    """vs_get_version 契约校验"""

    def test_version_success_not_empty_str(self, contract_alg):
        ret, version = contract_alg.get_version()
        assert ret == 0, f"获取版本号失败，返回码: {ret}"
        assert isinstance(version, str)
        assert len(version) > 0
        assert any(ch.isdigit() for ch in version)
        assert '.' in version

    def test_version_format(self, contract_alg):
        ret, version = contract_alg.get_version()
        assert ret == 0
        assert version.strip() == version, "版本号不应有首尾空格"
        assert version[0].isdigit() or version[0].lower() == 'v'
        parts = version.lower().lstrip('v').split('.')
        assert len(parts) >= 2, "版本号至少包含主/次两段"
        assert all(part.isdigit() for part in parts), "版本号各段应为数字"

    def test_version_repeat_consistent(self, contract_alg):
        versions = [contract_alg.get_version()[1] for _ in range(5)]
        assert all(v == versions[0] for v in versions), "多次获取版本号应一致"

    @pytest.mark.parametrize("buf_len", [20, 100])
    def test_version_buffer_len_boundary(self, contract_alg, buf_len):
        """PDF：缓冲区大小范围 [20, 100]，边界长度应成功"""
        buf = (c_char * buf_len)()
        ret = contract_alg.dll.vs_get_version(buf, buf_len)
        assert ret == 0, f"缓冲区长度 {buf_len} 获取版本号失败: {ret}"
        assert buf.value.decode('utf-8', errors='ignore')


# ============================ 1.2.2 初始化算法 ============================
class TestInitAlgContract:
    """vs_init_alg 契约校验"""

    def test_init_normal_no_raise(self, contract_alg):
        contract_alg.init_alg()

    def test_init_repeat_three_times(self, contract_alg):
        for _ in range(3):
            contract_alg.init_alg()

    def test_init_invalid_dll_path_raises(self):
        """无效 DLL 路径加载应抛 OSError（FileNotFoundError 是其子类）"""
        from core.api.vs_dll_api import VSAlgorithmDll
        with pytest.raises(OSError):
            VSAlgorithmDll(r"./libs/__not_exist_libstatus_alg__.dll")


# ============================ 1.2.3 添加加速度数据 ============================
class TestSendDataContract:
    """vs_send_data 契约校验：返回值仅 0/1，边界与极端整数不崩溃"""

    def test_return_value_in_valid_set(self, contract_alg):
        for _ in range(20):
            result = contract_alg.send_data(100, -50, 1000)
            assert result in (0, 1), f"返回值 {result} 不在合法集合 [0, 1]"

    @pytest.mark.parametrize("x,y,z", [
        (-65535, 0, 1000), (65535, 0, 1000), (0, -65535, 1000),
        (0, 65535, 1000), (0, 0, -65535), (0, 0, 65535),
        (0, 0, 0), (0, 0, 1000),
    ])
    def test_axis_boundary_values(self, contract_alg, x, y, z):
        result = contract_alg.send_data(x, y, z)
        assert isinstance(result, int)
        assert result in (0, 1)

    @pytest.mark.parametrize("x,y,z", [
        (-65536, 0, 1000), (65536, 0, 1000),
        (0, -65536, 1000), (0, 65536, 1000),
    ])
    def test_extreme_values_no_crash(self, contract_alg, x, y, z):
        """超出测量量程的整数输入，算法应处理而不崩溃"""
        result = contract_alg.send_data(x, y, z)
        assert isinstance(result, int)
        assert result in (0, 1)


# ============================ 1.2.7 设置采样率 ============================
class TestSetSampleRateContract:
    """vs_set_sample_rate：文档范围 [5,15]，0=成功，-1=失败"""

    @pytest.mark.parametrize("sr", [5.0, 6.25, 10.0, 12.5, 15.0])
    def test_in_range_returns_success(self, contract_alg, sr):
        ret = contract_alg.dll.vs_set_sample_rate(c_float(sr))
        assert ret == 0, f"采样率 {sr} 在范围内，应返回 0，实际 {ret}"

    @pytest.mark.parametrize("sr", [16.0, 20.0, 0.0, -1.0])
    def test_out_of_range_returns_fail(self, contract_alg, sr):
        ret = contract_alg.dll.vs_set_sample_rate(c_float(sr))
        assert ret == -1, f"采样率 {sr} 在范围外，应返回 -1，实际 {ret}"

    @pytest.mark.xfail(reason=XFAIL_SR_LOW, strict=False)
    @pytest.mark.parametrize("sr", [4.9, 1.0, 2.0, 0.1])
    def test_below_lower_bound_should_fail(self, contract_alg, sr):
        ret = contract_alg.dll.vs_set_sample_rate(c_float(sr))
        assert ret == -1, f"采样率 {sr} 低于下限 5，应返回 -1，实际 {ret}"


# ============================ 1.2.4 传入温度 ============================
class TestSetTempContract:
    """vs_set_temp：0=成功，<0=失败；范围沿用旧配置 [0, 45.5]"""

    @pytest.mark.parametrize("temp", [0.0, 20.0, 45.5, 45.4])
    def test_in_range_returns_success(self, contract_alg, temp):
        ret = contract_alg.set_temp(temp)
        assert isinstance(ret, int)
        assert ret == 0, f"温度 {temp} 在范围内，应返回 0，实际 {ret}"

    @pytest.mark.parametrize("temp", [-1.0, -0.1])
    def test_below_lower_bound_returns_fail(self, contract_alg, temp):
        ret = contract_alg.set_temp(temp)
        assert isinstance(ret, int)
        assert ret < 0, f"温度 {temp} 低于下限，应返回 <0，实际 {ret}"

    @pytest.mark.xfail(reason=XFAIL_TEMP_HIGH, strict=False)
    @pytest.mark.parametrize("temp", [45.6, 46.0, 100.0])
    def test_above_upper_bound_should_fail(self, contract_alg, temp):
        ret = contract_alg.set_temp(temp)
        assert ret < 0, f"温度 {temp} 高于上限 45.5，应返回 <0，实际 {ret}"

    def test_non_finite_no_crash(self, contract_alg):
        """NaN/Inf 等异常浮点不应导致崩溃，返回值应为整数（具体码位文档未规定）"""
        for temp in [float('nan'), float('inf'), -float('inf')]:
            ret = contract_alg.set_temp(temp)
            assert isinstance(ret, int)


# ============================ 1.2.5 传入湿度 ============================
class TestSetHumiContract:
    """vs_set_humi：0=成功，<0=失败；范围 [0, 100]"""

    @pytest.mark.parametrize("humi", [0, 50, 100])
    def test_in_range_returns_success(self, contract_alg, humi):
        ret = contract_alg.set_humi(humi)
        assert isinstance(ret, int)
        assert ret == 0, f"湿度 {humi} 在范围内，应返回 0，实际 {ret}"

    @pytest.mark.parametrize("humi", [-1, ])
    def test_below_lower_bound_returns_fail(self, contract_alg, humi):
        ret = contract_alg.set_humi(humi)
        assert isinstance(ret, int)
        assert ret < 0, f"湿度 {humi} 低于下限，应返回 <0，实际 {ret}"

    @pytest.mark.parametrize("humi", [101, 150])
    def test_above_upper_bound_returns_fail(self, contract_alg, humi):
        ret = contract_alg.set_humi(humi)
        assert isinstance(ret, int)
        assert ret < 0, f"湿度 {humi} 高于上限 100，应返回 <0，实际 {ret}"


# ============================ 1.2.13 设置跌倒灵敏度 ============================
class TestSetLevelContract:
    """vs_set_level 为 void 接口，仅校验边界与极端值不崩溃（无返回码可断言）"""

    @pytest.mark.parametrize("level", [0, 5, 10])
    def test_in_range_no_crash(self, contract_alg, level):
        contract_alg.set_level(level)

    @pytest.mark.parametrize("level", [-1, 11, 100])
    def test_out_of_range_no_crash(self, contract_alg, level):
        contract_alg.set_level(level)


# ============================ 时间戳纯计算接口 ============================
class TestTimestampContract:
    """vs_get_time_gap / vs_update_ts / TimestampUtil 打包往返"""

    BASE_UNIX = int(time.mktime((2025, 6, 15, 12, 0, 0, 0, 0, 0)))

    @pytest.mark.parametrize("interval", [0, 1, 60, 300, 3600, 7200, 86400, 43200])
    def test_time_gap_positive_interval(self, contract_alg, interval):
        t1 = TimestampUtil.to_packed_timestamp(self.BASE_UNIX)
        t2 = TimestampUtil.to_packed_timestamp(self.BASE_UNIX + interval)
        gap = contract_alg.extended.get_time_gap(t1, t2)
        assert gap == interval, f"时间间隔 {interval}s 计算错误，实际 {gap}"

    def test_time_gap_equal_times(self, contract_alg):
        t1 = TimestampUtil.to_packed_timestamp(self.BASE_UNIX)
        assert contract_alg.extended.get_time_gap(t1, t1) == 0

    def test_time_gap_t1_gt_t2_returns_zero(self, contract_alg):
        t1 = TimestampUtil.to_packed_timestamp(self.BASE_UNIX + 100)
        t2 = TimestampUtil.to_packed_timestamp(self.BASE_UNIX)
        assert contract_alg.extended.get_time_gap(t1, t2) == 0

    def test_time_gap_cross_month(self, contract_alg):
        t_m = time.mktime((2025, 1, 31, 23, 59, 0, 0, 0, 0))
        t1 = TimestampUtil.to_packed_timestamp(t_m)
        t2 = TimestampUtil.to_packed_timestamp(t_m + 120)
        assert contract_alg.extended.get_time_gap(t1, t2) == 120

    def test_time_gap_cross_year(self, contract_alg):
        t_y = time.mktime((2025, 12, 31, 23, 59, 0, 0, 0, 0))
        t1 = TimestampUtil.to_packed_timestamp(t_y)
        t2 = TimestampUtil.to_packed_timestamp(t_y + 120)
        assert contract_alg.extended.get_time_gap(t1, t2) == 120

    @pytest.mark.parametrize("skip", [0, 1, 60, 300, 3600, 86400, -300, -3600, -86400])
    def test_update_ts_offset_in_packed_domain(self, contract_alg, skip):
        """update_ts 在打包时间戳域做偏移；解包后应等于原始 Unix 时间 + skip 秒。"""
        packed = TimestampUtil.to_packed_timestamp(self.BASE_UNIX)
        raw = contract_alg.extended.update_ts(packed, skip)
        result_unix = TimestampUtil.from_packed_timestamp(raw & 0xFFFFFFFF)
        assert result_unix == self.BASE_UNIX + skip, \
            f"update_ts 偏移 {skip}s 错误: 期望 {self.BASE_UNIX + skip}, 实际 {result_unix}"

    @pytest.mark.parametrize("unix_ts", [
        int(time.mktime((2025, 1, 1, 0, 0, 0, 0, 0, 0))),
        int(time.mktime((2025, 6, 15, 12, 30, 45, 0, 0, 0))),
        int(time.mktime((2025, 12, 31, 23, 59, 59, 0, 0, 0))),
    ])
    def test_timestamp_pack_round_trip(self, unix_ts):
        packed = TimestampUtil.to_packed_timestamp(unix_ts)
        assert TimestampUtil.from_packed_timestamp(packed) == unix_ts


# ============================ 扩展：睡眠参数设置 ============================
class TestSetSleepParamsContract:
    """vs_set_sleep_params：code 101~105，值 [0, 65535]，失败返回非 0（实测 -5）"""

    @pytest.mark.parametrize("code", [101, 102, 103, 104, 105])
    def test_valid_code_returns_success(self, contract_alg, code):
        ret = contract_alg.extended.set_sleep_params(code, 1000.0)
        assert isinstance(ret, int)
        assert ret == 0, f"睡眠参数 code={code} 应返回 0，实际 {ret}"

    @pytest.mark.parametrize("code", [100, 106, 99, 200, -1])
    def test_invalid_code_returns_fail(self, contract_alg, code):
        ret = contract_alg.extended.set_sleep_params(code, 100.0)
        assert isinstance(ret, int)
        assert ret != 0, f"无效 code={code} 应返回非 0，实际 {ret}"

    @pytest.mark.parametrize("value", [-1.0, -0.1])
    def test_negative_value_returns_fail(self, contract_alg, value):
        ret = contract_alg.extended.set_sleep_params(101, value)
        assert isinstance(ret, int)
        assert ret != 0, f"负值 {value} 应返回非 0，实际 {ret}"

    @pytest.mark.xfail(reason=XFAIL_PARAM_VALUE_HIGH, strict=False)
    @pytest.mark.parametrize("value", [65535.1, 70000.0])
    def test_above_value_upper_bound_should_fail(self, contract_alg, value):
        ret = contract_alg.extended.set_sleep_params(101, value)
        assert ret != 0, f"值 {value} 大于 65535，应返回非 0，实际 {ret}"

    def test_repeated_same_code(self, contract_alg):
        for value in [10.0, 20.0, 30.0, 40.0, 50.0]:
            ret = contract_alg.extended.set_sleep_params(101, value)
            assert isinstance(ret, int)


# ============================ 扩展：浅睡眠标记 ============================
class TestLightSleepContract:
    """vs_set_data_by_light_sleep：实测 DLL 未做入参校验，契约仅为不崩溃 + 返回整数。"""

    @pytest.mark.parametrize("ts", [
        LIGHT_SLEEP_TS_RANGE[0], 2300000000, 2500000000, LIGHT_SLEEP_TS_RANGE[1],
    ])
    def test_valid_timestamp_no_crash(self, contract_alg, ts):
        ret = contract_alg.extended.set_data_by_light_sleep(ts, 0)
        assert isinstance(ret, int)

    @pytest.mark.parametrize("ts", [
        LIGHT_SLEEP_TS_RANGE[0] - 1, LIGHT_SLEEP_TS_RANGE[1] + 1, 0, -1,
    ])
    def test_invalid_timestamp_no_crash(self, contract_alg, ts):
        ret = contract_alg.extended.set_data_by_light_sleep(ts, 0)
        assert isinstance(ret, int)

    @pytest.mark.parametrize("is_awake", [0, 1, -1, 2, 10])
    def test_awake_value_no_crash(self, contract_alg, is_awake):
        ret = contract_alg.extended.set_data_by_light_sleep(2300000000, is_awake)
        assert isinstance(ret, int)


# ============================ 扩展：深睡眠恢复标记 ============================
class TestDeepSleepContract:
    """vs_set_data_by_deep_sleep：构造合法结构体调用，不崩溃且返回整数。"""

    def test_call_with_stage_info_no_crash(self, contract_alg):
        from core.model.sleep_stage import SleepStageInfo
        stage = SleepStageInfo()
        stage.stage = 2
        stage.start_ts = 2300000000
        stage.stop_ts = 2300000060
        ret = contract_alg.extended.set_data_by_deep_sleep(2300000000, stage, 0, 0)
        assert isinstance(ret, int)


# ============================ 扩展：丢失睡眠阶段 ============================
class TestLostSleepInfoContract:
    """vs_get_lost_sleep_info：返回列表，长度 0~10，结构体字段在合法范围。"""

    def test_returns_list(self, contract_alg):
        lost = contract_alg.extended.get_lost_sleep_info()
        assert isinstance(lost, list)
        assert 0 <= len(lost) <= 10

    def test_stage_fields_valid(self, contract_alg):
        lost = contract_alg.extended.get_lost_sleep_info()
        for stage in lost:
            assert 0 <= stage.stage <= 3
            assert stage.stop_ts >= stage.start_ts >= 0

    def test_multiple_calls_return_list(self, contract_alg):
        for _ in range(5):
            lost = contract_alg.extended.get_lost_sleep_info()
            assert isinstance(lost, list)
            assert 0 <= len(lost) <= 10
