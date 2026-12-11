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
from core.api import vs_api

from core.utils.assert_util import AssertUtil

# 创建 AssertUtil 实例
assert_util = AssertUtil()
from core.utils.sleep_util import SleepUtil
from core.utils.status_statistic_util import StatusStatisticUtil
from core.utils.fatigue_pressure_util import FatiguePressureUtil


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
        item._case_cache = {"result": None, "results": []}
    cache = item._case_cache
    
    step = item.current_step
    
    # 在初始化步骤时重置缓存（确保每个测试用例独立）
    init_steps = ["get_bedtime_and_wakeup_info", "get_awake_event_label"]
    if any(key in step for key in init_steps):
        cache["results"] = []

    # 创建 SleepUtil 实例（单例模式）
    if not hasattr(item, "_sleep_util"):
        item._sleep_util = SleepUtil()
    sleep_util = item._sleep_util

    # 创建 StatusStatisticUtil 实例（单例模式）
    if not hasattr(item, "_status_statistic_util"):
        item._status_statistic_util = StatusStatisticUtil()
    status_statistic_util = item._status_statistic_util

    # 创建 FatiguePressureUtil 实例（单例模式）
    if not hasattr(item, "_fatigue_pressure_util"):
        item._fatigue_pressure_util = FatiguePressureUtil()
    fatigue_pressure_util = item._fatigue_pressure_util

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
            cache["result"] = vs_api.use_steps.get_steps(sr=sr, path=path)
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
            cache["result"] = vs_api.use_intensity.get_intensity(sr=sr, path=path)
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
            result = vs_api.use_realtime_intensity.get_realtime_intensity(sr=sr, path=path)
            # 如果返回的是列表，取第一个值用于数值断言
            cache["result"] = result[0] if isinstance(result, list) and result else result
            allure.attach(f"列表长度: {len(result)}\n首个值: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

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
            result = vs_api.use_status.get_status(sr=sr, path=path, level=level, is_fall=is_fall)
            # 如果返回的是Status对象，取主要状态字符串用于断言
            if hasattr(result, 'get_status_message'):
                cache["result"], _ = result.get_status_message(result.status_list, result.is_fall)
            else:
                cache["result"] = result
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)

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
            result = vs_api.use_status.get_lie_status(sr=sr, path=path, level=level)
            # 如果返回的是LieStatus对象，调用其get_status_message方法获取状态字符串
            if hasattr(result, 'get_status_message') and hasattr(result, 'status_list'):
                cache["result"] = result.get_status_message(result.status_list)
            else:
                cache["result"] = result
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)


    # get_sleep_for_clothes(username, file_path) - 必要参数: username, file_path
    if "get_sleep_for_clothes" in step:
        params = step["get_sleep_for_clothes"]
        with allure.step(f"执行: 获取睡眠信息(二代标签)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_sleep_for_clothes 缺少必要参数: username"
            assert file_path is not None, "get_sleep_for_clothes 缺少必要参数: file_path"
            cache["result"] = vs_api.use_sleep.get_sleep_for_clothes(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_awake_event(username, file_path) - 必要参数: username, file_path
    if "get_awake_event" in step:
        params = step["get_awake_event"]
        with allure.step(f"执行: 获取睡醒事件"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_awake_event 缺少必要参数: username"
            assert file_path is not None, "get_awake_event 缺少必要参数: file_path"
            cache["result"] = vs_api.use_sleep.get_awake_event(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_temp(username) - 必要参数: username
    if "get_temp" in step:
        params = step["get_temp"]
        with allure.step(f"执行: 获取体表温度"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_temp 缺少必要参数: username"
            cache["result"] = vs_api.use_temp.get_temp(username=username)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_calorie(username) - 必要参数: username
    if "get_calorie" in step:
        params = step["get_calorie"]
        with allure.step(f"执行: 获取卡路里消耗"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_calorie 缺少必要参数: username"
            cache["result"] = vs_api.use_calorie.get_calorie(username=username)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_fatigue(username, file_path) - 必要参数: username, file_path
    if "get_fatigue" in step:
        params = step["get_fatigue"]
        with allure.step(f"执行: 获取疲劳指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_fatigue 缺少必要参数: username"
            assert file_path is not None, "get_fatigue 缺少必要参数: file_path"
            cache["result"] = vs_api.use_fatigue.get_fatigue(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_fatigue_by_ts(username, file_path, ts) - 必要参数: username, file_path, ts
    if "get_fatigue_by_ts" in step:
        params = step["get_fatigue_by_ts"]
        with allure.step(f"执行: 获取指定时间疲劳指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            ts = params.get("ts")
            assert username is not None, "get_fatigue_by_ts 缺少必要参数: username"
            assert file_path is not None, "get_fatigue_by_ts 缺少必要参数: file_path"
            assert ts is not None, "get_fatigue_by_ts 缺少必要参数: ts"
            cache["result"] = vs_api.use_fatigue.get_fatigue_by_ts(username=username, file_path=file_path, ts=ts)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_fatigue_history(username, file_path, ts) - 必要参数: username, file_path, ts
    if "get_fatigue_history" in step:
        params = step["get_fatigue_history"]
        with allure.step(f"执行: 获取历史疲劳指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            ts = params.get("ts")
            assert username is not None, "get_fatigue_history 缺少必要参数: username"
            assert file_path is not None, "get_fatigue_history 缺少必要参数: file_path"
            assert ts is not None, "get_fatigue_history 缺少必要参数: ts"
            cache["result"] = vs_api.use_fatigue.get_fatigue_history(username=username, file_path=file_path, ts=ts)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_pressure(username, file_path) - 必要参数: username, file_path
    if "get_pressure" in step:
        params = step["get_pressure"]
        with allure.step(f"执行: 获取压力指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_pressure 缺少必要参数: username"
            assert file_path is not None, "get_pressure 缺少必要参数: file_path"
            cache["result"] = vs_api.use_pressure.get_pressure(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_pressure_by_ts(username, file_path, ts) - 必要参数: username, file_path, ts
    if "get_pressure_by_ts" in step:
        params = step["get_pressure_by_ts"]
        with allure.step(f"执行: 获取指定时间压力指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            ts = params.get("ts")
            assert username is not None, "get_pressure_by_ts 缺少必要参数: username"
            assert file_path is not None, "get_pressure_by_ts 缺少必要参数: file_path"
            assert ts is not None, "get_pressure_by_ts 缺少必要参数: ts"
            cache["result"] = vs_api.use_pressure.get_pressure_by_ts(username=username, file_path=file_path, ts=ts)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_pressure_history(username, file_path, ts) - 必要参数: username, file_path, ts
    if "get_pressure_history" in step:
        params = step["get_pressure_history"]
        with allure.step(f"执行: 获取历史压力指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            ts = params.get("ts")
            assert username is not None, "get_pressure_history 缺少必要参数: username"
            assert file_path is not None, "get_pressure_history 缺少必要参数: file_path"
            assert ts is not None, "get_pressure_history 缺少必要参数: ts"
            cache["result"] = vs_api.use_pressure.get_pressure_history(username=username, file_path=file_path, ts=ts)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_humi(username) - 必要参数: username
    if "get_humi" in step:
        params = step["get_humi"]
        with allure.step(f"执行: 获取出汗量"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_humi 缺少必要参数: username"
            cache["result"] = vs_api.use_humi.get_humi(username=username)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_comfort_level(username) - 必要参数: username
    if "get_comfort_level" in step:
        params = step["get_comfort_level"]
        with allure.step(f"执行: 获取舒适度等级"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_comfort_level 缺少必要参数: username"
            cache["result"] = vs_api.use_comfort.get_comfort_level(username=username)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_comfort_level_by_humi(humi) - 必要参数: humi
    if "get_comfort_level_by_humi" in step:
        params = step["get_comfort_level_by_humi"]
        with allure.step(f"执行: 通过出汗量获取舒适度等级"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            humi = params.get("humi")
            assert humi is not None, "get_comfort_level_by_humi 缺少必要参数: humi"
            cache["result"] = vs_api.use_comfort.get_comfort_level_by_humi(humi=humi)
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_sleep_for_sc01(username, file_path) - 必要参数: username, file_path
    if "get_sleep_for_sc01" in step:
        params = step["get_sleep_for_sc01"]
        with allure.step(f"执行: 获取睡眠信息(SC01)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_sleep_for_sc01 缺少必要参数: username"
            assert file_path is not None, "get_sleep_for_sc01 缺少必要参数: file_path"
            cache["result"] = vs_api.use_sleep.get_sleep_for_sc01(username=username, file_path=file_path)   
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_sleep_for_mattress(username, file_path) - 必要参数: username, file_path
    if "get_sleep_for_mattress" in step:
        params = step["get_sleep_for_mattress"]
        with allure.step(f"执行: 获取睡眠信息(床垫)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_sleep_for_mattress 缺少必要参数: username"
            assert file_path is not None, "get_sleep_for_mattress 缺少必要参数: file_path"
            cache["result"] = vs_api.use_sleep.get_sleep_for_mattress(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_status_statistic(username, file_path) - 必要参数: username, file_path
    if "get_status_statistic" in step:
        params = step["get_status_statistic"]
        with allure.step(f"执行: 获取状态统计信息"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            file_path = params.get("file_path")
            assert username is not None, "get_status_statistic 缺少必要参数: username"
            assert file_path is not None, "get_status_statistic 缺少必要参数: file_path"
            cache["result"] = vs_api.use_status_statistic.get_status_statistic(username=username, file_path=file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 生成状态统计图表并附加到 Allure 报告
            try:
                print(f"\n[状态统计绘图] 开始生成图表...")
                plot_path = status_statistic_util.plot_status(cache["result"])
                if plot_path and os.path.exists(plot_path):
                    print(f"[状态统计绘图] 图表已保存: {plot_path}")
                    allure.attach.file(plot_path, name="状态统计图", attachment_type=allure.attachment_type.PNG)
                else:
                    print(f"[状态统计绘图] plot_status 返回 None 或文件不存在")
            except Exception as e:
                error_msg = f"图表生成失败: {type(e).__name__}: {e}"
                print(f"[状态统计绘图] {error_msg}")
                import traceback
                traceback.print_exc()
                allure.attach(error_msg, name="图表错误", attachment_type=allure.attachment_type.TEXT)

    # get_bedtime_and_wakeup_info(filename) - 必要参数: filename (工具函数)
    if "get_bedtime_and_wakeup_info" in step:
        # 重置缓存，确保每个测试用例独立
        cache["results"] = []
        params = step["get_bedtime_and_wakeup_info"]
        with allure.step(f"执行: 获取睡眠时间信息(文件名)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            filename = params.get("filename")
            assert filename is not None, "get_bedtime_and_wakeup_info 缺少必要参数: filename"
            cache["result"] = sleep_util.get_bedtime_and_wakeup_info(filename)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_awake_event_label(filename) - 必要参数: filename (工具函数)
    if "get_awake_event_label" in step:
        params = step["get_awake_event_label"]
        with allure.step(f"执行: 获取唤醒事件标签(文件名)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            filename = params.get("filename")
            assert filename is not None, "get_awake_event_label 缺少必要参数: filename"
            cache["result"] = sleep_util.get_awake_event_label(filename)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # ========== 断言动作：独立if（对标示例if resp_cfg:）==========
    if "assert_eq" in step:
        expected = step["assert_eq"]
        with allure.step(f"断言: 结果 == {expected}"):
            allure.attach(f"实际值: {cache['result']}\n期望值: == {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert_util.assert_eq(cache["result"], expected)

    if "assert_ge" in step:
        expected = step["assert_ge"]
        with allure.step(f"断言: 结果 >= {expected}"):
            allure.attach(f"实际值: {cache['result']}\n期望值: >= {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert_util.assert_ge(cache["result"], expected)

    if "assert_le" in step:
        expected = step["assert_le"]
        with allure.step(f"断言: 结果 <= {expected}"):
            allure.attach(f"实际值: {cache['result']}\n期望值: <= {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert_util.assert_le(cache["result"], expected)

    if "assert_ne" in step:
        expected = step["assert_ne"]
        with allure.step(f"断言: 结果 != {expected}"):
            allure.attach(f"实际值: {cache['result']}\n期望值: != {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert_util.assert_ne(cache["result"], expected)

    # assert_index_in_range - 断言指数列表所有值在 [min, max] 范围内
    if "assert_index_in_range" in step:
        params = step["assert_index_in_range"]
        with allure.step(f"断言: 指数列表值在范围内"):
            min_val = params.get("min")
            max_val = params.get("max")
            assert min_val is not None, "assert_index_in_range 缺少必要参数: min"
            assert max_val is not None, "assert_index_in_range 缺少必要参数: max"
            if len(cache["results"]) >= 1:
                index_data = cache["results"][-1]
                result, error_detail = fatigue_pressure_util.assert_index_in_range(index_data, min_val, max_val)
                allure.attach(error_detail, name="指数范围断言详情", attachment_type=allure.attachment_type.TEXT)
                print(f"\n【指数范围断言】")
                print(error_detail)
                assert result, f"指数范围断言失败\n{error_detail}"
            else:
                raise AssertionError("assert_index_in_range 需要至少一个前置步骤结果")

    # assert_awake_event - 断言唤醒事件标签（对比前两个步骤结果）
    if "assert_awake_event" in step:
        with allure.step(f"断言: 唤醒事件标签对比"):
            # 获取前两个步骤的结果
            # results[-2] = get_awake_event_label 的结果（实际标签）
            # results[-1] = get_awake_event 的结果（算法标签）
            if len(cache["results"]) >= 2:
                actual_label = cache["results"][-2]
                alg_label = cache["results"][-1]
                allure.attach(f"实际标签(文件名): {actual_label}\n算法标签: {alg_label}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
                sleep_util.assert_awake_event(actual_label, alg_label)
            else:
                raise AssertionError("assert_awake_event 需要至少两个前置步骤结果")

    # assert_bedtime_and_wakeup - 断言睡眠时间（对比前两个步骤结果）
    if "assert_bedtime_and_wakeup" in step:
        with allure.step(f"断言: 睡眠时间对比"):
            # 获取前两个步骤的结果
            # results[-2] = get_bedtime_and_wakeup_info 的结果（实际睡眠时间）
            # results[-1] = get_sleep_for_clothes 的结果（算法睡眠时间）
            if len(cache["results"]) >= 2:
                actual_info = cache["results"][-2]
                alg_info = cache["results"][-1]
                # 调用断言函数，获取详细误差信息
                result, bedtime_error, wakeup_error, error_detail = sleep_util.assert_bedtime_and_wakeup(actual_info, alg_info)
                # 将误差信息添加到 Allure 报告
                allure.attach(error_detail, name="睡眠时间误差详情", attachment_type=allure.attachment_type.TEXT)
                # 在终端输出误差信息
                print(f"\n【睡眠时间误差统计】")
                print(f"  入睡时间误差: {bedtime_error:.2f} 分钟")
                print(f"  清醒时间误差: {wakeup_error:.2f} 分钟")
                print(f"  综合结果: {'通过' if result else '失败'}")
                assert result, f"睡眠时间断言失败\n{error_detail}"
            else:
                raise AssertionError("assert_bedtime_and_wakeup 需要至少两个前置步骤结果")

    # assert_sleep_info_default - 断言无睡眠数据时返回默认值
    if "assert_sleep_info_default" in step:
        with allure.step(f"断言: 无睡眠数据返回默认值"):
            if len(cache["results"]) >= 1:
                sleep_data = cache["results"][-1]
                result, error_detail = sleep_util.assert_sleep_info_default(sleep_data)
                allure.attach(error_detail, name="默认值验证详情", attachment_type=allure.attachment_type.TEXT)
                print(f"\n【无睡眠数据默认值验证】")
                print(error_detail)
                assert result, f"无睡眠数据默认值验证失败\n{error_detail}"
            else:
                raise AssertionError("assert_sleep_info_default 需要至少一个前置步骤结果")

    # assert_status_statistic - 断言状态统计结果
    if "assert_status_statistic" in step:
        params = step["assert_status_statistic"]
        with allure.step(f"断言: 状态统计结果"):
            expected_status = params.get("expected_status")
            assert expected_status is not None, "assert_status_statistic 缺少必要参数: expected_status"
            if len(cache["results"]) >= 1:
                status_data = cache["results"][-1]
                result, error_detail = status_statistic_util.assert_status_statistic(status_data, expected_status)
                allure.attach(error_detail, name="状态统计断言详情", attachment_type=allure.attachment_type.TEXT)
                print(f"\n【状态统计断言】")
                print(error_detail)
                assert result, f"状态统计断言失败\n{error_detail}"
            else:
                raise AssertionError("assert_status_statistic 需要至少一个前置步骤结果")

    return True
