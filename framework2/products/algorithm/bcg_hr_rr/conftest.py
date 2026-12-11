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
import shutil
import time
import allure
import pytest

from core.api import VSAlgorithmApi
vs_api = VSAlgorithmApi()

# ========== 用例级DLL状态隔离 ==========
# DLL 的算法状态（设备类型/增益/参数/内部帧计数等）是进程级静态的：ctypes 对同一路径
# 重复 LoadLibrary 会复用同一镜像，因此每个步骤新建 VSAlgorithmApi 实例也清不掉上一个
# 用例设置过的值（initBcgAlgAPI 同样不会重置设备类型）。为了保证"未设置过任何参数时读到
# 默认值"这类用例不受前面用例影响，每个用例加载一份独立的DLL拷贝镜像。
_DLL_ISO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "dll_isolation")
shutil.rmtree(_DLL_ISO_DIR, ignore_errors=True)  # 清理上次运行残留(此时旧进程已退出, 文件已解锁)
os.makedirs(_DLL_ISO_DIR, exist_ok=True)
_dll_iso_seq = 0


@pytest.fixture(autouse=True)
def isolate_dll_state():
    """每个用例使用独立的DLL镜像，保证用例间互不影响。"""
    global _dll_iso_seq
    from core.api import dll_config

    _dll_iso_seq += 1
    fresh_path = os.path.join(_DLL_ISO_DIR, f"{os.getpid()}_{_dll_iso_seq}.dll")
    shutil.copyfile(dll_config.DLL_PATH, fresh_path)
    dll_config.set_dll_path(fresh_path)
    try:
        yield
    finally:
        dll_config.reset_dll_path()

from core.utils.assert_util import AssertUtil
# 创建 AssertUtil 实例
assert_util = AssertUtil()

from core.utils.heart_resp_util import HeartRespUtil
hr_rr_util = HeartRespUtil()

from core.utils.workflow_util import WorkflowUtil

from core.utils.hrv_sleep_util import HrvSleepUtil
# 创建 HrvSleepUtil 实例
hrv_sleep_util = HrvSleepUtil()

from core.utils.bcg_status_util import BcgStatusUtil
# 创建 BcgStatusUtil 实例
bcg_status_util = BcgStatusUtil()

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
    
    # 在测试用例的第一个步骤时重置缓存（确保每个测试用例独立）
    if getattr(item, "current_step_no", 0) == 0:
        cache["results"] = []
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
            cache["results"].append(cache["result"])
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
            cache["results"].append(cache["result"])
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
            cache["results"].append(cache["result"])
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
            cache["results"].append(cache["result"])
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
            cache["results"].append(cache["result"])
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)


    

    # get_temp(username) - 必要参数: username
    if "get_temp" in step:
        params = step["get_temp"]
        with allure.step(f"执行: 获取体表温度"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_temp 缺少必要参数: username"
            cache["result"] = vs_api.use_temp.get_temp(username=username)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_calorie(username) - 必要参数: username
    if "get_calorie" in step:
        params = step["get_calorie"]
        with allure.step(f"执行: 获取卡路里消耗"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_calorie 缺少必要参数: username"
            cache["result"] = vs_api.use_calorie.get_calorie(username=username)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_fatigue(username) - 必要参数: username
    if "get_fatigue" in step:
        params = step["get_fatigue"]
        with allure.step(f"执行: 获取疲劳指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_fatigue 缺少必要参数: username"
            cache["result"] = vs_api.use_fatigue.get_fatigue(username=username)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_pressure(username) - 必要参数: username
    if "get_pressure" in step:
        params = step["get_pressure"]
        with allure.step(f"执行: 获取压力指数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_pressure 缺少必要参数: username"
            cache["result"] = vs_api.use_pressure.get_pressure(username=username)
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
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_comfort_level(username) - 必要参数: username
    if "get_comfort_level" in step:
        params = step["get_comfort_level"]
        with allure.step(f"执行: 获取舒适度等级"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            username = params.get("username")
            assert username is not None, "get_comfort_level 缺少必要参数: username"
            cache["result"] = vs_api.use_comfort.get_comfort_level(username=username)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_comfort_level_by_humi(humi) - 必要参数: humi
    if "get_comfort_level_by_humi" in step:
        params = step["get_comfort_level_by_humi"]
        with allure.step(f"执行: 通过出汗量获取舒适度等级"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            humi = params.get("humi")
            assert humi is not None, "get_comfort_level_by_humi 缺少必要参数: humi"
            cache["result"] = vs_api.use_comfort.get_comfort_level_by_humi(humi=humi)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_ref_data_for_heart(file_path) - 必要参数: file_path (工具函数)
    if "get_ref_data_for_heart" in step:
        params = step["get_ref_data_for_heart"]
        with allure.step(f"执行: 获取对标心率数据"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            assert file_path is not None, "get_ref_data_for_heart 缺少必要参数: file_path"
            cache["result"] = hr_rr_util.get_ref_data_for_heart(file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)
    
    # get_ref_data_for_resp(file_path) - 必要参数: file_path (工具函数)
    if "get_ref_data_for_resp" in step:
        params = step["get_ref_data_for_resp"]
        with allure.step(f"执行: 获取对标呼吸数据"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            assert file_path is not None, "get_ref_data_for_resp 缺少必要参数: file_path"
            cache["result"] = hr_rr_util.get_ref_data_for_resp(file_path)
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # load_direct_hr_result(file_path) - 读算法直接输出的心率结果（result文件，col1=心率, col0=时间戳）
    if "load_direct_hr_result" in step:
        params = step["load_direct_hr_result"]
        with allure.step(f"执行: 读取直接心率结果"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            assert file_path is not None, "load_direct_hr_result 缺少必要参数: file_path"
            hr_vals, hr_ts = hr_rr_util.get_direct_hr_result(file_path)
            cache["result"] = (hr_vals, hr_ts)
            cache["results"].append(cache["result"])
            allure.attach(f"心率结果点数: {len(hr_vals)}", name="返回值", attachment_type=allure.attachment_type.TEXT)
            _png = os.path.join("logs", f"direct_hr_{os.getpid()}.png")
            if hr_rr_util.plot_sequence(hr_vals, _png,
                                        title=f"Direct HR - {os.path.basename(file_path)}",
                                        ylabel="bpm"):
                allure.attach.file(_png, name="心率结果序列图", attachment_type=allure.attachment_type.PNG)

    # load_direct_rr_result(file_path) - 读算法直接输出的呼吸结果（result文件，col2=呼吸, col0=时间戳）
    if "load_direct_rr_result" in step:
        params = step["load_direct_rr_result"]
        with allure.step(f"执行: 读取直接呼吸结果"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            assert file_path is not None, "load_direct_rr_result 缺少必要参数: file_path"
            rr_vals, rr_ts = hr_rr_util.get_direct_rr_result(file_path)
            cache["result"] = (rr_vals, rr_ts)
            cache["results"].append(cache["result"])
            allure.attach(f"呼吸结果点数: {len(rr_vals)}", name="返回值", attachment_type=allure.attachment_type.TEXT)
            _png = os.path.join("logs", f"direct_rr_{os.getpid()}.png")
            if hr_rr_util.plot_sequence(rr_vals, _png,
                                        title=f"Direct RR - {os.path.basename(file_path)}",
                                        ylabel="rpm"):
                allure.attach.file(_png, name="呼吸结果序列图", attachment_type=allure.attachment_type.PNG)

    # ========== 业务动作：算法结果计算与断言 ==========
    
    # calculate_correlation - 按时间戳匹配计算皮尔逊相关系数（过滤-1.0无效数据）
    # results[-2] = get_heart_rate/get_respiration 的结果
    # results[-1] = get_ref_data_for_heart/get_ref_data_for_resp 的结果
    if "calculate_correlation" in step:
        params = step["calculate_correlation"]
        with allure.step(f"执行: 按时间戳匹配计算皮尔逊相关系数"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            save_plot = params.get("save_plot", True)
            title_prefix = params.get("title_prefix", "heart_rate")
            if len(cache["results"]) >= 2:
                alg_result = cache["results"][-2]
                ref_result = cache["results"][-1]
                alg_values, alg_timestamps = alg_result
                ref_values, ref_timestamps = ref_result
                corr_result = hr_rr_util.calculate_correlation(alg_timestamps, alg_values,
                                                               ref_timestamps, ref_values,
                                                               save_plot=save_plot,
                                                               title_prefix=title_prefix)
                cache["result"] = corr_result[0]
                cache["results"].append(cache["result"])
                allure.attach(f"皮尔逊相关系数: {cache['result']:.4f}", name="返回值", attachment_type=allure.attachment_type.TEXT)
                if len(corr_result) >= 4 and corr_result[3]:
                    allure.attach.file(corr_result[3], name="相关系数对比图", attachment_type=allure.attachment_type.PNG)
            else:
                raise AssertionError("calculate_correlation 需要至少两个前置步骤结果")
    
    # calculate_accuracy - 计算准确度（过滤-1.0无效数据）
    # results[-2] = get_heart_rate/get_respiration 的结果
    # results[-1] = get_ref_data_for_heart/get_ref_data_for_resp 的结果
    if "calculate_accuracy" in step:
        params = step["calculate_accuracy"]
        with allure.step(f"执行: 计算准确度"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            save_plot = params.get("save_plot", True)
            error_threshold = params.get("error_threshold", 0.1)
            title_prefix = params.get("title_prefix", "heart_rate")
            if len(cache["results"]) >= 2:
                alg_result = cache["results"][-2]
                ref_result = cache["results"][-1]
                alg_values, alg_timestamps = alg_result
                ref_values, ref_timestamps = ref_result
                accuracy_result = hr_rr_util.calculate_accuracy(alg_timestamps, alg_values,
                                                               ref_timestamps, ref_values,
                                                               error_threshold=error_threshold,
                                                               save_plot=save_plot,
                                                               title_prefix=title_prefix)
                cache["result"] = accuracy_result[0]
                cache["results"].append(cache["result"])
                allure.attach(f"准确度: {cache['result']:.4f}", name="返回值", attachment_type=allure.attachment_type.TEXT)
                if len(accuracy_result) >= 5 and accuracy_result[4]:
                    allure.attach.file(accuracy_result[4], name="准确度对比图", attachment_type=allure.attachment_type.PNG)
            else:
                raise AssertionError("calculate_accuracy 需要至少两个前置步骤结果")
    
    # get_heart_rate(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_heart_rate" in step:
        params = step["get_heart_rate"]
        with allure.step(f"执行: 获取心率"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_heart_rate 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_heart_rate.get_heart_rate(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 画心率结果序列折线图并挂入 Allure 报告
            os.makedirs("output", exist_ok=True)
            _png = os.path.join("output", f"heart_seq_{int(time.time()*1000)}.png")
            if hr_rr_util.plot_sequence(result.get_data(), _png,
                                        title=f"Heart Rate - {os.path.basename(file_path)}",
                                        ylabel="bpm"):
                allure.attach.file(_png, name="心率结果序列图", attachment_type=allure.attachment_type.PNG)
    
    # get_respiration(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_respiration" in step:
        params = step["get_respiration"]
        with allure.step(f"执行: 获取呼吸率"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_respiration 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_respiration.get_respiration(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 画呼吸结果序列折线图并挂入 Allure 报告
            os.makedirs("output", exist_ok=True)
            _png = os.path.join("output", f"resp_seq_{int(time.time()*1000)}.png")
            if hr_rr_util.plot_sequence(result.get_data(), _png,
                                        title=f"Respiration - {os.path.basename(file_path)}",
                                        ylabel="rpm"):
                allure.attach.file(_png, name="呼吸结果序列图", attachment_type=allure.attachment_type.PNG)

    # get_respiration_with_gain(file_path, device_type, resp_gain) - 呼吸暂停检测专用（呼吸增益8）
    if "get_respiration_with_gain" in step:
        params = step["get_respiration_with_gain"]
        with allure.step(f"执行: 按指定呼吸增益获取呼吸率"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            resp_gain = params.get("resp_gain")
            assert file_path is not None, "get_respiration_with_gain 缺少必要参数: file_path"
            assert resp_gain is not None, "get_respiration_with_gain 缺少必要参数: resp_gain"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_respiration.get_respiration_with_gain(
                file_path=file_path, device_type=device_type, resp_gain=resp_gain)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 画呼吸结果序列折线图并挂入 Allure 报告
            os.makedirs("output", exist_ok=True)
            _png = os.path.join("output", f"resp_apnea_gain{resp_gain}_{int(time.time()*1000)}.png")
            if hr_rr_util.plot_sequence(result.get_data(), _png,
                                        title=f"Respiration(gain={resp_gain}) - {os.path.basename(file_path)}",
                                        ylabel="rpm"):
                allure.attach.file(_png, name="呼吸暂停检测序列图", attachment_type=allure.attachment_type.PNG)

    # get_hrv(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_hrv" in step:
        params = step["get_hrv"]
        with allure.step(f"执行: 获取HRV(SDNN)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_hrv 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_hrv.get_hrv(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_sleep_stage(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_sleep_stage" in step:
        params = step["get_sleep_stage"]
        with allure.step(f"执行: 获取睡眠阶段"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_sleep_stage 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_sleep_stage.get_sleep_stage(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_bcg_hr_status(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_bcg_hr_status" in step:
        params = step["get_bcg_hr_status"]
        with allure.step(f"执行: 获取心率BCG活动状态"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_bcg_hr_status 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_bcg_status.get_bcg_hr_status(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(f"状态数量: {len(cache['result'][0])}\n状态值: {cache['result'][0]}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_bcg_resp_status(file_path, device_type) - 必要参数: file_path, device_type (业务方法)
    if "get_bcg_resp_status" in step:
        params = step["get_bcg_resp_status"]
        with allure.step(f"执行: 获取呼吸BCG活动状态"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            assert file_path is not None, "get_bcg_resp_status 缺少必要参数: file_path"
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_bcg_status.get_bcg_resp_status(file_path=file_path, device_type=device_type)
            del alg_instance
            cache["result"] = result.to_tuple()
            cache["results"].append(cache["result"])
            allure.attach(f"状态数量: {len(cache['result'][0])}\n状态值: {cache['result'][0]}", name="返回值", attachment_type=allure.attachment_type.TEXT)
            # 画呼吸状态时序图并挂入 Allure
            os.makedirs("output", exist_ok=True)
            _png = os.path.join("output", f"resp_status_{int(time.time()*1000)}.png")
            if bcg_status_util.plot_bcg_status(cache["result"][0], cache["result"][1],
                                               save_path=_png, status_type="resp"):
                allure.attach.file(_png, name="呼吸状态时序图", attachment_type=allure.attachment_type.PNG)

    # run_complete_workflow(file_path, device_type, sr) - 必要参数: file_path, device_type, sr (业务方法)
    if "run_complete_workflow" in step:
        params = step["run_complete_workflow"]
        with allure.step(f"执行: 运行完整工作流"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            file_path = params.get("file_path")
            device_type = params.get("device_type", 1)
            sr = params.get("sr", 64)
            assert file_path is not None, "run_complete_workflow 缺少必要参数: file_path"
            from core.business.complete_workflow_biz import CompleteWorkflowBiz
            alg_instance = VSAlgorithmApi()
            biz = CompleteWorkflowBiz(alg_instance)
            cache["result"] = biz.run_complete_workflow(file_path=file_path, device_type=device_type, sr=sr)
            del biz
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # ========== 业务动作：API 契约级（版本号/设备类型/增益/数据传入返回码/初始化/空数据）==========

    # get_version() -> {"version": str, "ret": int}
    if "get_version" in step:
        with allure.step(f"执行: 获取算法版本号"):
            alg_instance = VSAlgorithmApi()
            result = alg_instance.use_contract.get_version()
            del alg_instance
            cache["result"] = result
            cache["results"].append(cache["result"])
            allure.attach(str(result), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_default_device_type() -> int 标量
    if "get_default_device_type" in step:
        with allure.step(f"执行: 获取默认设备类型"):
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.get_default_device_type()
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"默认设备类型: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_and_get_device_type(value, baseline=?) -> {"set_ret", "get_val"}
    if "set_and_get_device_type" in step:
        params = step["set_and_get_device_type"]
        with allure.step(f"执行: 设置并读回设备类型"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            baseline = params.get("baseline")
            assert value is not None, "set_and_get_device_type 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_and_get_device_type(value, baseline)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_default_hr_gain() / get_default_resp_gain() -> int 标量
    if "get_default_hr_gain" in step:
        with allure.step(f"执行: 获取默认心率增益"):
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.get_default_hr_gain()
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"默认心率增益: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    if "get_default_resp_gain" in step:
        with allure.step(f"执行: 获取默认呼吸增益"):
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.get_default_resp_gain()
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"默认呼吸增益: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_and_get_hr_gain(value, baseline=?) -> {"set_ret", "get_val"}
    if "set_and_get_hr_gain" in step:
        params = step["set_and_get_hr_gain"]
        with allure.step(f"执行: 设置并读回心率增益"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            baseline = params.get("baseline")
            assert value is not None, "set_and_get_hr_gain 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_and_get_hr_gain(value, baseline)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_and_get_resp_gain(value, baseline=?) -> {"set_ret", "get_val"}
    if "set_and_get_resp_gain" in step:
        params = step["set_and_get_resp_gain"]
        with allure.step(f"执行: 设置并读回呼吸增益"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            baseline = params.get("baseline")
            assert value is not None, "set_and_get_resp_gain 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_and_get_resp_gain(value, baseline)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_heart_data_value(value) -> int 返回码标量
    if "set_heart_data_value" in step:
        params = step["set_heart_data_value"]
        with allure.step(f"执行: 单帧心率数据传入"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            assert value is not None, "set_heart_data_value 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_heart_data_value(value)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"返回码: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_resp_data_value(value) -> int 返回码标量
    if "set_resp_data_value" in step:
        params = step["set_resp_data_value"]
        with allure.step(f"执行: 单帧呼吸数据传入"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            assert value is not None, "set_resp_data_value 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_resp_data_value(value)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"返回码: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # set_raw_bcg_value(value) -> int 返回码标量
    if "set_raw_bcg_value" in step:
        params = step["set_raw_bcg_value"]
        with allure.step(f"执行: 单帧原始BCG数据传入"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            value = params.get("value")
            assert value is not None, "set_raw_bcg_value 缺少必要参数: value"
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.set_raw_bcg_value(value)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(f"返回码: {cache['result']}", name="返回值", attachment_type=allure.attachment_type.TEXT)

    # init_alg(times) -> {"rets", "all_zero"}
    if "init_alg" in step:
        params = step["init_alg"] or {}
        with allure.step(f"执行: 重复初始化算法"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            times = params.get("times", 1)
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.init_alg(times)
            del alg_instance
            cache["results"].append(cache["result"])
            allure.attach(str(cache["result"]), name="返回值", attachment_type=allure.attachment_type.TEXT)

    # get_empty_results() -> dict 各 get 接口空数据返回值
    if "get_empty_results" in step:
        with allure.step(f"执行: 空数据下读取各查询接口"):
            alg_instance = VSAlgorithmApi()
            cache["result"] = alg_instance.use_contract.get_empty_results()
            del alg_instance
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

    # assert_all_values_eq: 断言结果序列里每个值都等于 expected（用于边界无效数据全程返回固定值）
    if "assert_all_values_eq" in step:
        expected = step["assert_all_values_eq"]
        with allure.step(f"断言: 序列所有值 == {expected}"):
            data_list = cache["result"][0] if isinstance(cache["result"], (tuple, list)) else []
            bad = [v for v in data_list if abs(v - expected) > 1e-6]
            allure.attach(f"序列长度: {len(data_list)}\n非{expected}值个数: {len(bad)}\n前5个异常值: {bad[:5]}",
                          name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert len(bad) == 0, f"序列应全部为 {expected}，但有 {len(bad)} 个值不符，前5个: {bad[:5]}"

    # assert_last_value_between: {min, max} 断言结果序列最后一个值落在 [min, max] 区间（用于稳态边界值）
    if "assert_last_value_between" in step:
        params = step["assert_last_value_between"]
        lo, hi = params["min"], params["max"]
        with allure.step(f"断言: 末值在 [{lo}, {hi}]"):
            data_list = cache["result"][0] if isinstance(cache["result"], (tuple, list)) else []
            last = data_list[-1] if data_list else None
            allure.attach(f"序列长度: {len(data_list)}\n末值: {last}\n期望区间: [{lo}, {hi}]",
                          name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert last is not None, "结果序列为空"
            assert lo <= last <= hi, f"末值 {last} 不在区间 [{lo}, {hi}]"

    # assert_no_value: 断言结果序列里不出现某个值（用于"一定没有呼吸暂停"等负向约束）
    if "assert_no_value" in step:
        banned = step["assert_no_value"]
        with allure.step(f"断言: 序列不出现值 {banned}"):
            data_list = cache["result"][0] if isinstance(cache["result"], (tuple, list)) else []
            hits = [v for v in data_list if abs(v - banned) < 1e-6]
            allure.attach(f"序列长度: {len(data_list)}\n出现值{banned}的次数: {len(hits)}",
                          name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert len(hits) == 0, f"序列中不应出现值 {banned}，但出现了 {len(hits)} 次"

    # assert_result_field: {field, expected} - 断言上一步 dict/对象结果里某字段等于期望值
    if "assert_result_field" in step:
        params = step["assert_result_field"]
        field = params["field"]
        expected = params["expected"]
        with allure.step(f"断言: 结果字段 {field} == {expected}"):
            if isinstance(cache["result"], dict):
                actual = cache["result"].get(field)
            else:
                actual = getattr(cache["result"], field, None)
            allure.attach(f"字段: {field}\n实际值: {actual}\n期望值: == {expected}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert actual == expected, f"字段 {field}: 预期 {expected}, 实际 {actual}"

    # assert_version_ok - 断言版本号接口 ret==0、非空、且以 'libBCG V' 开头
    if "assert_version_ok" in step:
        with allure.step(f"断言: 版本号获取成功且格式正确"):
            r = cache["result"]
            ver = r.get("version", "") if isinstance(r, dict) else ""
            ret = r.get("ret", -1) if isinstance(r, dict) else -1
            allure.attach(f"ret={ret}\nversion={ver!r}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
            assert ret == 0, f"版本号返回码应为0，实际 {ret}"
            assert isinstance(ver, str) and len(ver) > 0, "版本号字符串为空"
            assert ver.startswith("libBCG V"), f"版本号格式应为 'libBCG Vx.x.x'，实际 {ver!r}"

    # assert_correlation - 断言相关系数（对比前一个步骤结果的相关系数）
    if "assert_correlation" in step:
        params = step["assert_correlation"]
        with allure.step(f"断言: 相关系数"):
            if isinstance(params, dict):
                expected_corr = params.get("expected_corr", 0.8)
            else:
                expected_corr = float(params)
            if cache["results"]:
                corr = cache["results"][-1]
                allure.attach(f"实际相关系数: {corr:.4f}\n期望相关系数: >= {expected_corr:.4f}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
                is_pass, msg = hr_rr_util.assert_correlation(corr, expected_corr)
                assert is_pass, msg
            else:
                raise AssertionError("assert_correlation 需要前置步骤结果")

    # assert_accuracy - 断言准确度（对比前一个步骤结果的准确度）
    if "assert_accuracy" in step:
        params = step["assert_accuracy"]
        with allure.step(f"断言: 准确度"):
            if isinstance(params, dict):
                expected_acc = params.get("expected_accuracy", 0.8)
            else:
                expected_acc = float(params)
            if cache["results"]:
                accuracy = cache["results"][-1]
                allure.attach(f"实际准确度: {accuracy:.4f}\n期望准确度: >= {expected_acc:.4f}", name="断言详情", attachment_type=allure.attachment_type.TEXT)
                is_pass, msg = hr_rr_util.assert_accuracy(accuracy, expected_acc)
                assert is_pass, msg
            else:
                raise AssertionError("assert_accuracy 需要前置步骤结果")

    # assert_workflow_result - 断言工作流结果是否符合预期
    if "assert_workflow_result" in step:
        with allure.step(f"断言: 工作流结果"):
            if cache["results"]:
                workflow_result = cache["results"][-1]
                allure.attach(str(workflow_result), name="工作流结果", attachment_type=allure.attachment_type.TEXT)
                workflow_util = WorkflowUtil(workflow_result)
                is_pass, msg = workflow_util.assert_workflow_result()
                assert is_pass, msg
            else:
                raise AssertionError("assert_workflow_result 需要前置步骤结果")

    # assert_hrv_result - 断言HRV结果有效性（SDNN数量>0且值在合理范围内）
    if "assert_hrv_result" in step:
        with allure.step(f"断言: HRV结果有效性"):
            if cache["results"]:

                from datetime import datetime
                result_tuple = cache["results"][-1]
                sdnn_list, timestamp_list = result_tuple
                allure.attach(f"有效SDNN数量: {len(sdnn_list)}\nSDNN值: {sdnn_list}",
                              name="HRV结果", attachment_type=allure.attachment_type.TEXT)
                # 先生成并附加HRV图表，保证即使断言失败也能在 Allure 中查看
                run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
                plot_save_path = os.path.join(output_dir, f"{run_time}-hrv_sdnn.png")
                hrv_sleep_util.plot_hrv(sdnn_list, timestamp_list, save_path=plot_save_path)
                if os.path.exists(plot_save_path):
                    allure.attach.file(plot_save_path, name="HRV SDNN趋势图", attachment_type=allure.attachment_type.PNG)
                # 再执行有效性断言
                is_pass, msg = hrv_sleep_util.assert_hrv_result(sdnn_list, timestamp_list)
                assert is_pass, msg
            else:
                raise AssertionError("assert_hrv_result 需要前置步骤结果")

    # assert_sleep_stage_result - 断言睡眠阶段结果有效性（数量>0且值在[1,4]范围内）
    if "assert_sleep_stage_result" in step:
        with allure.step(f"断言: 睡眠阶段结果有效性"):
            if cache["results"]:

                from datetime import datetime
                result_tuple = cache["results"][-1]
                stage_list, timestamp_list = result_tuple
                allure.attach(f"睡眠阶段数量: {len(stage_list)}\n阶段值: {stage_list}",
                              name="睡眠阶段结果", attachment_type=allure.attachment_type.TEXT)
                # 先生成并附加睡眠分期图，保证即使断言失败也能在 Allure 中查看
                run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
                plot_save_path = os.path.join(output_dir, f"{run_time}-sleep_stage.png")
                hrv_sleep_util.plot_sleep_stage(stage_list, timestamp_list, save_path=plot_save_path)
                if os.path.exists(plot_save_path):
                    allure.attach.file(plot_save_path, name="睡眠分期Hypnogram图", attachment_type=allure.attachment_type.PNG)
                # 再执行有效性断言
                is_pass, msg = hrv_sleep_util.assert_sleep_stage_result(stage_list, timestamp_list)
                assert is_pass, msg
            else:
                raise AssertionError("assert_sleep_stage_result 需要前置步骤结果")

    # assert_bcg_status_result - 断言BCG状态结果有效性（数量>0且值在有效枚举范围内）
    # 心率BCG状态有效范围 [0,4]：0-未知(数据不足), 1-无人, 2-安静, 3-体动, 4-使用中未知
    # 呼吸BCG状态有效范围 [0,2]：0-未知, 1-呼吸, 2-呼吸暂停
    if "assert_bcg_status_result" in step:
        params = step["assert_bcg_status_result"] or {}
        status_type = params.get("status_type", "hr") if isinstance(params, dict) else "hr"
        with allure.step(f"断言: BCG状态结果有效性"):
            if cache["results"]:

                from datetime import datetime
                result_tuple = cache["results"][-1]
                status_list, timestamp_list = result_tuple
                type_desc = "心率BCG" if status_type == "hr" else "呼吸BCG"
                allure.attach(f"{type_desc}状态数量: {len(status_list)}\n状态值: {status_list}",
                              name=f"{type_desc}状态结果", attachment_type=allure.attachment_type.TEXT)
                # 先生成并附加状态图，保证即使断言失败也能在 Allure 中查看
                run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
                plot_save_path = os.path.join(output_dir, f"{run_time}-bcg_{status_type}_status.png")
                bcg_status_util.plot_bcg_status(status_list, timestamp_list, save_path=plot_save_path, status_type=status_type)
                if os.path.exists(plot_save_path):
                    allure.attach.file(plot_save_path, name=f"{type_desc}状态图", attachment_type=allure.attachment_type.PNG)
                # 再执行有效性断言
                is_pass, msg = bcg_status_util.assert_bcg_status_result(status_list, timestamp_list, status_type=status_type)
                assert is_pass, msg
            else:
                raise AssertionError("assert_bcg_status_result 需要前置步骤结果")

    return True
