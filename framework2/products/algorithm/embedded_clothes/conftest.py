"""
数据结构类：封装一个类来代表一个复杂的数据结构，如Response类
工具类：封装一个类来实现一个与业务无关的特定功能，如MyLog类，RestClient类等。
业务类：分为接口封装类和具体业务类
    |---接口封装类：如Jenkins类，用来封装某个具体的业务下的接口，内部包含大量具体的接口封装方法。
    |       |---接口封装方法：用来封装具体http接口的方法，也可以用来封装其他协议的接口。放在接口封装类里。如run_groovy。
    |---具体业务类：如JenkinsOperation类，用来封装这个业务下的各种业务方法。
    |       |---业务封装方法：用来封装具有一定业务意义的业务逻辑，放在具体业务类里。如create_job_with_dsl
工具方法：单独实现特定功能的方法，通常与业务无关。如clear_log。    
"""

import os
import allure
import pytest

from core.api.vs_dll_api import VSAlgorithmDll
from core.utils.assert_util import AssertUtil
from core.utils.step_util import StepUtil
from core.utils.intensity_util import IntensityUtil
from core.utils.turnover_util import TurnoverUtil
from core.utils.fatigue_util import FatigueIndexUtil
from core.utils.pressure_util import PressureIndexUtil
from core.utils.sleep_util import SleepStageUtil

# 初始化算法实例
_alg = VSAlgorithmDll(r"./libs/libstatus_alg_v1.2.24.dll")

# 获取业务实例
sport_step = _alg.use_dll_process_step
sport_intensity = _alg.use_dll_process_intensity
posture_recognize = _alg.use_dll_process_posture
turnover_detection = _alg.use_dll_process_turnover
fatigue_index = _alg.use_dll_process_fatigue
pressure_index = _alg.use_dll_process_pressure
sleep_stage = _alg.use_dll_process_sleep_stage
calorie = _alg.use_dll_process_calorie

# 初始化工具类实例（模块级单例）
_assert_util = AssertUtil()
_step_util = StepUtil()
_intensity_util = IntensityUtil()
_turnover_util = TurnoverUtil()
_fatigue_util = FatigueIndexUtil()
_pressure_util = PressureIndexUtil()
_sleep_util = SleepStageUtil()


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """为 YAML 用例设置 Allure 标题和描述"""
    for item in items:
        # 获取 YAML 用例的 name 字段作为 Allure 标题
        if hasattr(item, 'yaml_node') and item.yaml_node:
            case_name = item.yaml_node.get('name', item.name)
            allure.dynamic.title(case_name)
            # 设置 Allure 用例描述
            if case_name:
                allure.dynamic.description(f"YAML 测试用例: {case_name}")


def pytest_yaml_run_step(item):
    # 对标示例 item.resp：同用例全步骤共用缓存，用例首次进入初始化
    if not hasattr(item, "_case_cache"):
        item._case_cache = {"result": None}
    cache = item._case_cache
    step = item.current_step

    # ========== 业务动作：全部独立if（对标示例if req:）==========
    
    # get_steps(sr, path) - 必要参数: sr, path
    if "get_steps" in step:
        params = step["get_steps"]
        with allure.step(f"执行: 获取运动步数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            assert sr is not None, "get_steps 缺少必要参数: sr"
            assert path is not None, "get_steps 缺少必要参数: path"
            cache["result"] = sport_step.get_steps(sr=sr, path=path)
            # 计算数据时长（小时），用于阈值断言
            try:
                with open(path, 'r') as f:
                    lines = [l.strip() for l in f if l.strip()]
                duration_hours = len(lines) / sr / 3600
                cache["duration_hours"] = duration_hours
                allure.attach(
                    f"数据点数: {len(lines)}\n采样率: {sr}Hz\n时长: {duration_hours*3600:.1f}s ({duration_hours:.4f}h)",
                    name="数据时长", attachment_type=allure.attachment_type.TEXT
                )
            except Exception:
                cache["duration_hours"] = None
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_intensity(sr, path) - 必要参数: sr, path
    if "get_intensity" in step:
        params = step["get_intensity"]
        with allure.step(f"执行: 获取运动强度"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            assert sr is not None, "get_intensity 缺少必要参数: sr"
            assert path is not None, "get_intensity 缺少必要参数: path"
            cache["result"] = sport_intensity.get_intensity(sr=sr, path=path)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_realtime_intensity(sr, path) - 必要参数: sr, path
    if "get_realtime_intensity" in step:
        params = step["get_realtime_intensity"]
        with allure.step(f"执行: 获取实时运动强度"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            assert sr is not None, "get_realtime_intensity 缺少必要参数: sr"
            assert path is not None, "get_realtime_intensity 缺少必要参数: path"
            result = sport_intensity.get_realtime_intensity(sr=sr, path=path)
            cache["result"] = result
            allure.attach(f"列表长度: {len(result)}\n列表内容: {result}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_status(sr, path, level=5, is_fall=False) - 必要参数: sr, path; 可选参数: level, is_fall
    if "get_status" in step:
        params = step["get_status"]
        with allure.step(f"执行: 获取运动姿态状态"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            # 支持两种参数名: sample_rate/sr, file_path/path
            sr = params.get("sample_rate", params.get("sr"))
            path = params.get("file_path", params.get("path"))
            level = params.get("level", 5)
            is_fall = params.get("is_fall", False)
            assert sr is not None, "get_status 缺少必要参数: sr/sample_rate"
            assert path is not None, "get_status 缺少必要参数: path/file_path"
            result = posture_recognize.get_status(sr=sr, path=path, level=level, is_fall=is_fall)
            # 如果返回的是Status对象，取主要状态字符串用于断言
            if hasattr(result, 'get_status_message'):
                cache["result"], _ = result.get_status_message(result.status_list, result.is_fall)
            else:
                cache["result"] = result
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 跌倒相关用例：单独 attach 冲击力详情
            if is_fall and hasattr(result, 'fall_impact_list'):
                with allure.step("跌倒冲击力详情"):
                    allure.attach(result.impact_summary(), name="跌倒冲击力统计",
                                  attachment_type=allure.attachment_type.TEXT)
                    if result.fall_impact_list:
                        allure.attach(
                            "索引,冲击力\n" + "\n".join(f"{i},{v}" for i, v in enumerate(result.fall_impact_list)),
                            name="冲击力采样序列(CSV)",
                            attachment_type=allure.attachment_type.CSV
                        )

    # get_lie_status(sr, path, level=5) - 必要参数: sr, path; 可选参数: level
    if "get_lie_status" in step:
        params = step["get_lie_status"]
        with allure.step(f"执行: 获取躺姿状态"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            level = params.get("level", 5)
            assert sr is not None, "get_lie_status 缺少必要参数: sr"
            assert path is not None, "get_lie_status 缺少必要参数: path"
            result = posture_recognize.get_lie_status(sr=sr, path=path, level=level)
            # 如果返回的是LieStatus对象，调用其get_status_message方法获取状态字符串
            if hasattr(result, 'get_status_message') and hasattr(result, 'status_list'):
                cache["result"] = result.get_status_message(result.status_list)
            else:
                cache["result"] = result
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_turnover_times(sr, path) - 必要参数: sr, path
    if "get_turnover_times" in step:
        params = step["get_turnover_times"]
        with allure.step(f"执行: 获取翻身次数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            assert sr is not None, "get_turnover_times 缺少必要参数: sr"
            assert path is not None, "get_turnover_times 缺少必要参数: path"
            cache["result"] = turnover_detection.get_turnover_times(sr=sr, path=path)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_fatigue_index_list(sr, path, interval_seconds) - 必要参数: sr, path
    if "get_fatigue_index_list" in step:
        params = step["get_fatigue_index_list"]
        with allure.step(f"执行: 获取疲劳指数序列"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            interval = params.get("interval_seconds", 30)
            assert sr is not None, "get_fatigue_index_list 缺少必要参数: sr"
            assert path is not None, "get_fatigue_index_list 缺少必要参数: path"
            cache["result"] = fatigue_index.get_fatigue_index_list(
                sr=sr, path=path, interval_seconds=interval)
            allure.attach(
                f"列表长度: {len(cache['result'])}\n列表内容: {cache['result']}",
                name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_pressure_index_list(sr, path, category, interval_seconds, fixed_acc) - 必要参数: sr, path
    if "get_pressure_index_list" in step:
        params = step["get_pressure_index_list"]
        with allure.step(f"执行: 获取压力指数序列"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            category = params.get("category", "temperature")
            interval = params.get("interval_seconds", 5)
            fixed_acc = tuple(params.get("fixed_acc", [0, 0, 0]))
            assert sr is not None, "get_pressure_index_list 缺少必要参数: sr"
            assert path is not None, "get_pressure_index_list 缺少必要参数: path"
            result = pressure_index.get_pressure_index_list(
                sr=sr, path=path, category=category,
                interval_seconds=interval, fixed_acc=fixed_acc)
            cache["result"] = result
            allure.attach(
                f"压力序列: {result['pressure']}\n环境序列: {result['env']}\n偏离序列: {result['deviation']}",
                name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_sleep_stages(sr, path, ts_path, sleep_params) - 必要参数: sr, path
    if "get_sleep_stages" in step:
        params = step["get_sleep_stages"]
        with allure.step(f"执行: 获取睡眠阶段序列"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path") or params.get("acc_path")
            ts_path = params.get("ts_path")
            sleep_params = params.get("sleep_params")
            assert sr is not None, "get_sleep_stages 缺少必要参数: sr"
            assert path is not None, "get_sleep_stages 缺少必要参数: path"
            report = sleep_stage.get_sleep_stages(
                sr=sr, acc_path=path, ts_path=ts_path, sleep_params=sleep_params)
            cache["result"] = report
            ratios = report.stat_ratios()
            allure.attach(str(report), name="返回值", attachment_type=allure.attachment_type.TEXT)
            allure.attach(
                f"REM: {ratios['REM']:.2f}%\n浅睡: {ratios['LIGHT']:.2f}%\n深睡: {ratios['DEEP']:.2f}%",
                name="睡眠占比", attachment_type=allure.attachment_type.TEXT)

    # get_calorie(sr, path) - 必要参数: sr, path
    if "get_calorie" in step:
        params = step["get_calorie"]
        with allure.step(f"执行: 获取卡路里消耗"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            sr = params.get("sr")
            path = params.get("path")
            assert sr is not None, "get_calorie 缺少必要参数: sr"
            assert path is not None, "get_calorie 缺少必要参数: path"
            cache["result"] = calorie.get_calorie(sr=sr, path=path)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # ========== 断言动作：独立if（对标示例if resp_cfg:）==========
    if "assert_step" in step:
        params = step["assert_step"]
        actual_step = params.get("actual_step")
        alg_step = cache.get("result")
        with allure.step(f"断言: 计步算法值与真实对标值误差在20%范围内"):
            allure.attach(f"算法返回步数: {alg_step}\n真实对标步数: {actual_step}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert alg_step is not None, "assert_step 缺少前置步骤结果，请确保前面有 get_steps 步骤"
            assert actual_step is not None, "assert_step 缺少必要参数: actual_step"
            _step_util.assert_step(actual_step=actual_step, alg_step=alg_step)

    if "assert_step_max" in step:
        params = step["assert_step_max"]
        alg_step = cache.get("result")
        duration_hours = cache.get("duration_hours")
        if "rate_per_minute" in params:
            rate = params["rate_per_minute"]
            duration_minutes = duration_hours * 60 if duration_hours is not None else None
            max_step = rate * duration_minutes if duration_minutes is not None else float('inf')
            with allure.step(f"断言: 计步数 ≤ {rate}步/分钟 × {duration_minutes:.4f}min = {max_step:.2f}"):
                allure.attach(
                    f"算法返回步数: {alg_step}\n时长: {duration_minutes:.4f}min\n阈值: {rate}步/分钟 × {duration_minutes:.4f}min = {max_step:.2f}",
                    name="断言详情", attachment_type=allure.attachment_type.TEXT
                )
        else:
            rate_per_hour = params.get("rate_per_hour", 10)
            max_step = rate_per_hour * duration_hours if duration_hours is not None else float('inf')
            with allure.step(f"断言: 计步数 ≤ {rate_per_hour}步/小时 × {duration_hours:.4f}h = {max_step:.2f}"):
                allure.attach(
                    f"算法返回步数: {alg_step}\n时长: {duration_hours:.4f}h\n阈值: {rate_per_hour}步/小时 × {duration_hours:.4f}h = {max_step:.2f}",
                    name="断言详情", attachment_type=allure.attachment_type.TEXT
                )
        assert alg_step is not None, "assert_step_max 缺少前置步骤结果，请确保前面有 get_steps 步骤"
        _step_util.assert_step_max(alg_step=alg_step, max_step=max_step)

    if "assert_realtime_intensity_trend" in step:
        intensity_list = cache.get("result")
        with allure.step(f"断言: 实时运动强度上升趋势"):
            allure.attach(f"实时运动强度列表: {intensity_list}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert intensity_list is not None, "assert_realtime_intensity_trend 缺少前置步骤结果，请确保前面有 get_realtime_intensity 步骤"
            assert isinstance(intensity_list, list), "前置步骤返回值必须是列表类型"
            assert _intensity_util.assert_realtime_intensity_trend(intensity_list), "实时运动强度不满足上升趋势"

    if "assert_realtime_intensity_rise_trend" in step:
        intensity_list = cache.get("result")
        with allure.step(f"断言: 实时运动强度整体上升趋势"):
            allure.attach(f"实时运动强度列表: {intensity_list}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert intensity_list is not None, "assert_realtime_intensity_rise_trend 缺少前置步骤结果，请确保前面有 get_realtime_intensity 步骤"
            assert isinstance(intensity_list, list), "前置步骤返回值必须是列表类型"
            assert _intensity_util.assert_realtime_intensity_rise_trend(intensity_list), "实时运动强度不满足整体上升趋势"

    if "assert_realtime_intensity_down_trend" in step:
        intensity_list = cache.get("result")
        with allure.step(f"断言: 实时运动强度下降趋势"):
            allure.attach(f"实时运动强度列表: {intensity_list}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert intensity_list is not None, "assert_realtime_intensity_down_trend 缺少前置步骤结果，请确保前面有 get_realtime_intensity 步骤"
            assert isinstance(intensity_list, list), "前置步骤返回值必须是列表类型"
            assert _intensity_util.assert_realtime_intensity_down_trend(intensity_list), "实时运动强度不满足下降趋势"

    if "assert_realtime_intensity_zero_exist" in step:
        intensity_list = cache.get("result")
        with allure.step(f"断言: 实时运动强度列表中存在0值（安静状态）"):
            allure.attach(f"实时运动强度列表: {intensity_list}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert intensity_list is not None, "assert_realtime_intensity_zero_exist 缺少前置步骤结果，请确保前面有 get_realtime_intensity 步骤"
            assert isinstance(intensity_list, list), "前置步骤返回值必须是列表类型"
            assert _intensity_util.assert_realtime_intensity_zero_exist(intensity_list), "实时运动强度列表中不存在0值"

    if "assert_eq" in step:
        expected = step["assert_eq"]
        actual = cache["result"]
        if isinstance(actual, list):
            actual = actual[0]
        with allure.step(f"断言: 结果 == {expected}"):
            allure.attach(f"实际值: {actual}\n期望值: == {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            _assert_util.assert_eq(actual, expected)

    if "assert_ge" in step:
        expected = step["assert_ge"]
        actual = cache["result"]
        if isinstance(actual, list):
            actual = actual[0]
        with allure.step(f"断言: 结果 >= {expected}"):
            allure.attach(f"实际值: {actual}\n期望值: >= {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            _assert_util.assert_ge(actual, expected)

    if "assert_le" in step:
        expected = step["assert_le"]
        actual = cache["result"]
        if isinstance(actual, list):
            actual = actual[0]
        with allure.step(f"断言: 结果 <= {expected}"):
            allure.attach(f"实际值: {actual}\n期望值: <= {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            _assert_util.assert_le(actual, expected)

    if "assert_turnover_zero" in step:
        params = step["assert_turnover_zero"]
        actual_turnover_times = params.get("actual_turnover_times")
        alg_turnover_times = cache.get("result")
        with allure.step(f"断言: 翻身次数一致性"):
            allure.attach(f"实际翻身次数: {actual_turnover_times}\n算法翻身次数: {alg_turnover_times}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert alg_turnover_times is not None, "assert_turnover_zero 缺少前置步骤结果，请确保前面有 get_turnover_times 步骤"
            assert actual_turnover_times is not None, "assert_turnover_zero 缺少必要参数: actual_turnover_times"
            assert _turnover_util.assert_turnover_zero(actual_turnover_times=actual_turnover_times, alg_turnover_times=alg_turnover_times), "翻身次数断言失败"

    if "assert_fatigue_non_decreasing" in step:
        params = step["assert_fatigue_non_decreasing"]
        fatigue_values = cache.get("result")
        tolerance = params.get("tolerance", 0.05)
        with allure.step(f"断言: 疲劳指数非递减（容忍度 {tolerance}）"):
            allure.attach(f"疲劳指数序列: {fatigue_values}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert fatigue_values is not None, "assert_fatigue_non_decreasing 缺少前置步骤结果，请确保前面有 get_fatigue_index_list 步骤"
            assert isinstance(fatigue_values, list), "前置步骤返回值必须是列表类型"
            _fatigue_util.assert_non_decreasing(fatigue_values, tolerance)

    if "assert_pressure_monotonic" in step:
        params = step["assert_pressure_monotonic"]
        result = cache.get("result")
        tolerance = params.get("tolerance", 0.05)
        with allure.step(f"断言: 压力指数单调性（容忍度 {tolerance}）"):
            assert result is not None, "assert_pressure_monotonic 缺少前置步骤结果，请确保前面有 get_pressure_index_list 步骤"
            allure.attach(f"压力序列: {result['pressure']}\n偏离序列: {result['deviation']}",
                          name="断言详情", attachment_type=allure.attachment_type.TEXT)
            _pressure_util.assert_monotonic(result["pressure"], result["deviation"], tolerance)

    if "assert_pressure_trend" in step:
        result = cache.get("result")
        with allure.step(f"断言: 压力指数整体趋势不下降"):
            assert result is not None, "assert_pressure_trend 缺少前置步骤结果，请确保前面有 get_pressure_index_list 步骤"
            pressure_values = result["pressure"]
            allure.attach(f"压力序列: {pressure_values}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert len(pressure_values) >= 2, "压力指数序列不足 2 个观测段，无法判断趋势"
            assert pressure_values[-1] >= pressure_values[0], \
                f"压力指数末段 {pressure_values[-1]} 小于首段 {pressure_values[0]}，整体趋势下降"

    if "assert_sleep_ratio" in step:
        params = step["assert_sleep_ratio"]
        report = cache.get("result")
        reference_path = params.get("reference_path")
        max_error = params.get("max_error", 20.0)
        with allure.step(f"断言: 睡眠分期占比误差 ≤ {max_error}%"):
            assert report is not None, "assert_sleep_ratio 缺少前置步骤结果，请确保前面有 get_sleep_stages 步骤"
            assert reference_path is not None, "assert_sleep_ratio 缺少必要参数: reference_path"
            alg_ratios = report.stat_ratios()
            ref_ratios = _sleep_util.parse_apple_reference(reference_path)
            allure.attach(
                f"算法占比: { {k: round(v, 2) for k, v in alg_ratios.items()} }\n"
                f"参考占比: { {k: round(v, 2) for k, v in ref_ratios.items()} }",
                name="断言详情", attachment_type=allure.attachment_type.TEXT)
            _sleep_util.assert_ratio_close(alg_ratios, ref_ratios, max_error)
            
            
            
    return True