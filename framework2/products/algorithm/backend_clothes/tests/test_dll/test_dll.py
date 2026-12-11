# -*- coding: utf-8 -*-
"""
简单测试 vs_dll_api.dll 接口
测试所有注册的接口，包括不存在的函数以暴露问题
"""
import ctypes
from ctypes import cdll, c_char_p, c_int, c_longlong, c_float, POINTER, byref
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from core.api.dll_structs import SleepInfo, CStatusInfo
from core.api.dll_config import DLL_PATH  # 全局统一DLL路径配置(core/api)

# 定义类型别名
C_STR = c_char_p
C_INT = c_int
C_LL = c_longlong
C_FLOAT = c_float

def _to_cstr(text):
    if not isinstance(text, str):
        return text
    return text.encode("utf-8")

def _from_cstr(c_str):
    if not c_str:
        return ""
    return c_str.decode("utf-8")

def _get_functions_to_test():
    """返回要测试的函数列表
    格式: (函数名, 参数类型列表, 返回类型, 测试参数, 描述)
    """
    return [
        ("vsCalorieGetVersionAPI", [], C_STR, (), "获取算法版本号"),
        ("vsCalorieInitAlgAPI", [C_STR], None, ("test_user",), "初始化算法"),
        ("vsCalorieAddDataAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT, C_INT, C_INT, C_INT, C_INT], None,
         ("test_user", "mac001", 1234567890, 36.5, 50, 0, 100, 5, 3), "添加实时采集数据"),
        ("vsCalorieGetTempAPI", [C_STR], C_FLOAT, ("test_user",), "获取实时体表温度"),
        ("vsCalorieGetCaloriesAPI", [C_STR], C_INT, ("test_user",), "获取实时卡路里"),
        ("vsCalorieGetStepsAPI", [C_STR], C_INT, ("test_user",), "获取实时步数"),
        ("vsCalorieGetStatusAPI", [C_STR], C_INT, ("test_user",), "获取实时运动状态"),
        ("vsCalorieGetHumiAPI", [C_STR], C_INT, ("test_user",), "获取实时出汗量"),
        ("vsCalorieGetIntensityAPI", [C_STR], C_INT, ("test_user",), "获取实时运动强度"),
        ("vsCalorieGetRealtimeIntensityAPI", [C_STR], C_INT, ("test_user",), "获取实时运动强度(10秒均值)"),
        ("vsCalorieGetFatigueAPI", [C_STR], C_INT, ("test_user",), "获取疲劳指数"),
        ("vsCalorieGetPressureAPI", [C_STR], C_INT, ("test_user",), "获取压力指数"),
        ("vsCalorieGetTempByTsAPI", [C_STR, C_LL], C_FLOAT, ("test_user", 1234567890), "获取指定时间体表温度"),
        ("vsCalorieGetCaloriesByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间卡路里"),
        ("vsCalorieGetStepsByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间步数"),
        ("vsCalorieGetStatusByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间运动状态"),
        ("vsCalorieGetHumiByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间出汗量"),
        ("vsCalorieGetIntensityByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间运动强度"),
        ("vsCalorieGetRealtimeIntensityByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间实时运动强度"),
        ("vsCalorieGetFatigueByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间疲劳指数"),
        ("vsCalorieGetPressureByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间压力指数"),
        ("vsCalorieClearDataAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "清除早于指定时间的缓存数据"),
        ("vsCalorieGetClothesNumAPI", [C_STR], C_INT, ("test_user",), "获取用户绑定衣服数量"),
        ("vsCalorieDeleteClothesAPI", [C_STR, C_STR], C_INT, ("test_user", "mac001"), "解绑指定MAC设备"),
        ("vsCalorieSetParamsAPI", [C_INT, C_FLOAT], C_INT, (1, 0.5), "算法参数配置"),
        ("vsCalorieGetAllUsernamesAPI", [], C_STR, (), "获取所有用户名"),
        ("vsCalorieHumiToComfortLevelAPI", [C_INT], C_INT, (50,), "出汗量转舒适度等级"),
        ("vsCalorieSetUserInfoAPI", [C_STR, C_INT, C_INT, C_FLOAT, C_FLOAT], C_INT,
         ("test_user", 1, 30, 175.0, 70.0), "录入用户基础资料"),
        ("vsCalorieAddHistoryDataAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT, C_INT, C_INT, C_INT, C_INT], None,
         ("test_user", "mac001", 1234567890, 36.5, 50, 0, 100, 5, 3), "添加历史缓存数据"),
        ("vsCalorieGetHistoryTempByTsAPI", [C_STR, C_LL], C_FLOAT, ("test_user", 1234567890), "获取指定时间缓存体表温度"),
        ("vsCalorieGetHistoryCaloriesByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存卡路里"),
        ("vsCalorieGetHistoryStepsByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存步数"),
        ("vsCalorieGetHistoryStatusByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存运动状态"),
        ("vsCalorieGetHistoryHumiByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存出汗量"),
        ("vsCalorieGetHistoryIntensityByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存运动强度"),
        ("vsCalorieGetHistoryRealtimeIntensityByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存实时运动强度"),
        ("vsCalorieGetHistoryFatigueByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存疲劳指数"),
        ("vsCalorieGetHistoryPressureByTsAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间缓存压力指数"),
        ("vsCalorieClearHistoryDataAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "清除历史缓存数据"),
        ("vsCalorieInitSleepAlgAPI", [C_STR], None, ("test_user",), "初始化睡眠算法"),
        ("vsCalorieAddSleepStageAPI", [C_STR, C_STR, C_LL, C_INT, C_INT, C_INT, C_FLOAT, C_INT, C_INT, C_INT], None,
         ("test_user", "mac001", 1234567890, 3600, 1, 5, 36.5, 0, 0, 0), "添加睡眠阶段数据"),
        ("vsCalorieGetSleepInfoAPI", [C_STR, POINTER(SleepInfo)], C_INT, ("test_user", SleepInfo()), "获取睡眠综合信息"),
        ("vsCalorieClearSleepAlgAPI", [C_STR], None, ("test_user",), "清除睡眠缓存"),
        ("vsCalorieInitSleepAlgForSC01API", [C_STR], None, ("test_user",), "初始化睡眠算法(一代标签SC01)"),
        ("vsCalorieAddSleepStageForSC01API", [C_STR, C_STR, C_LL, C_INT, C_FLOAT, C_INT, C_INT, C_INT], None,
         ("test_user", "mac001", 1234567890, 3600, 36.5, 50, 0, 5), "添加睡眠数据(一代标签SC01)"),
        ("vsCalorieGetSleepInfoForSC01API", [C_STR, POINTER(SleepInfo)], C_INT, ("test_user", SleepInfo()), "获取睡眠信息(一代标签SC01)"),
        ("vsCalorieClearSleepAlgForSC01API", [C_STR], None, ("test_user",), "清除睡眠缓存(一代标签SC01)"),
        ("vsCalorieInitSleepAlgForMattressAPI", [C_STR], C_INT, ("test_user",), "初始化睡眠算法(床垫)"),
        ("vsCalorieAddSleepDataForMattressAPI", [C_STR, C_STR, C_LL, C_INT, C_INT, C_INT, C_INT, C_INT, C_INT, C_INT, C_INT, C_INT], C_INT,
         ("test_user", "mac001", 1234567890, 3600, 70, 16, 0, 85, 90, 10, 5, 3), "添加睡眠数据(床垫)"),
        ("vsCalorieGetSleepInfoForMattressAPI", [C_STR, POINTER(SleepInfo)], C_INT, ("test_user", SleepInfo()), "获取睡眠信息(床垫)"),
        ("vsCalorieClearSleepAlgForMattressAPI", [C_STR], None, ("test_user",), "清除睡眠缓存(床垫)"),
        ("vsMattressClearDataAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "初始化床垫数据"),
        ("vsMattressAddDataAPI", [C_STR, C_STR, C_LL, C_INT, C_INT, C_INT, C_INT, C_INT, C_INT], C_INT,
         ("test_user", "mac001", 1234567890, 70, 16, 0, 85, 120, 80), "添加床垫实时数据"),
        ("vsMattressGetHeartRateAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间床垫心率"),
        ("vsMattressGetRespRateAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间床垫呼吸"),
        ("vsMattressGetSbpAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间高压"),
        ("vsMattressGetDbpAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间低压"),
        ("vsMattressGetBpRiskAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取血压风险指数"),
        ("vsGetWakeUpEventAPI", [C_STR], C_INT, ("test_user",), "获取是否为睡醒事件"),
        ("vsCalorieInitStatusStatisticAlgAPI", [C_STR], C_INT, ("test_user",), "初始化状态统计算法"),
        ("vsCalorieAddCacheDataForStatusStatisticAlgAPI", [C_STR, C_STR, C_LL, C_LL, C_INT, C_INT, C_FLOAT, C_INT, C_INT, C_INT], C_INT,
         ("test_user", "mac001", 1234567890, 1234571490, 1, 5, 36.5, 0, 0, 3), "为状态统计算法添加数据"),
        ("vsCalorieGetStatusInfoAPI", [C_STR, POINTER(CStatusInfo)], C_INT, ("test_user", (CStatusInfo * 200)()), "获取状态统计结果"),
        ("vsCalorieClearStatusStatisticAlgAPI", [C_STR], C_INT, ("test_user",), "清理状态统计算法"),
        # ===================== 新增接口 1.2.64~75 (PDF第5版) =====================
        ("vsCalorieGetUsedClothesAPI", [C_STR, C_LL], C_STR, ("test_user", 1234567890), "获取指定时间使用中的衣服MAC"),
        ("vsMattressGetStatusAPI", [C_STR, C_LL], C_INT, ("test_user", 1234567890), "获取指定时间床垫状态"),
        ("vsInitFallCheckAlgAPI", [C_STR], C_INT, ("test_user",), "初始化跌倒检测算法"),
        ("vsAddSleepStageForFallCheckAlgAPI", [C_STR, C_LL, C_INT], C_INT, ("test_user", 1234567890, 1), "添加睡眠阶段(跌倒检测)"),
        ("vsFallCheckAlgAPI", [C_STR, C_LL, C_INT], C_INT, ("test_user", 1234567890, 0), "跌倒检测"),
        ("vsClearFallCheckAlgAPI", [C_STR], C_INT, ("test_user",), "清除跌倒检测算法"),
        ("vsGetFusedSleepInfoAPI", [C_STR, POINTER(SleepInfo)], C_INT, ("test_user", SleepInfo()), "获取融合睡眠信息"),
        ("vsCalorieSetTimeZoneAPI", [C_STR, C_FLOAT], C_INT, ("test_user", 8.0), "设置时区"),
        ("vsCalorieSetSyncTimeAPI", [C_STR, POINTER(C_LL), C_INT], C_INT,
         ("test_user", (C_LL * 2)(1234567890, 1234571490), 2), "设置用户同步时间"),
        ("vsCalorieSetUserTypeAPI", [C_STR, C_INT], C_INT, ("test_user", 0), "设置用户类型"),
        ("vsCalorieAddProneSleepingAPI", [C_STR, C_STR, C_LL, C_INT], C_INT,
         ("test_user", "mac001", 1234567890, 3600), "添加俯卧睡眠数据"),
        ("vsCalorieGetProneSleepingCountAPI", [C_STR], C_INT, ("test_user",), "获取俯卧睡眠次数"),
        # ===================== 新增 V1.2.37 床垫HRV/睡眠阶段实时+历史接口 (SOBM-188/189) =====================
        ("vsMattressAddHrvAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT], C_INT,
         ("test_user", "AA:BB:CC:DD:EE:FF", 1786000000000, 50.0, 2), "写入实时HRV值及质量"),
        ("vsMattressAddSleepStageAPI", [C_STR, C_STR, C_LL, C_INT], C_INT,
         ("test_user", "AA:BB:CC:DD:EE:FF", 1786000000000, 2), "写入实时睡眠阶段"),
        ("vsMattressGetHrvAPI", [C_STR, C_LL], C_FLOAT, ("test_user", 1786000000000), "查询实时HRV"),
        ("vsMattressGetHrvQualityAPI", [C_STR, C_LL], C_INT, ("test_user", 1786000000000), "查询实时HRV质量"),
        ("vsMattressGetSleepStageAPI", [C_STR, C_LL], C_INT, ("test_user", 1786000000000), "查询实时睡眠阶段"),
        ("vsMattressAddHistoryHrvAPI", [C_STR, C_STR, C_LL, C_FLOAT, C_INT], C_INT,
         ("test_user", "AA:BB:CC:DD:EE:FF", 1786000000000, 50.0, 2), "写入历史HRV值及质量"),
        ("vsMattressAddHistorySleepStageAPI", [C_STR, C_STR, C_LL, C_INT], C_INT,
         ("test_user", "AA:BB:CC:DD:EE:FF", 1786000000000, 2), "写入历史睡眠阶段"),
        ("vsMattressGetHistoryHrvAPI", [C_STR, C_LL], C_FLOAT, ("test_user", 1786000000000), "查询历史HRV"),
        ("vsMattressGetHistoryHrvQualityAPI", [C_STR, C_LL], C_INT, ("test_user", 1786000000000), "查询历史HRV质量"),
        ("vsMattressGetHistorySleepStageAPI", [C_STR, C_LL], C_INT, ("test_user", 1786000000000), "查询历史睡眠阶段"),
        ("vsMattressClearHistoryDataAPI", [C_STR, C_LL], C_INT, ("test_user", 1786000000000), "清除床垫历史缓存"),
    ]

def test_dll_functions():
    dll_path = DLL_PATH

    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")

        functions_to_test = _get_functions_to_test()

        print("="*80)
        print("开始测试各个接口...")
        print("="*80)

        success_count = 0
        fail_count = 0
        missing_count = 0
        missing_functions = []

        for func_name, argtypes, restype, args, description in functions_to_test:
            try:
                # 获取函数
                func = getattr(dll, func_name)

                # 设置参数类型和返回类型
                if argtypes:
                    func.argtypes = argtypes
                if restype:
                    func.restype = restype

                # 转换参数
                c_args = tuple(_to_cstr(arg) if isinstance(arg, str) else arg for arg in args)

                # 调用函数
                result = func(*c_args)

                # 处理返回值
                if restype == C_STR:
                    result = _from_cstr(result)

                print(f"✓ {func_name:45} | {description:30} | 返回值: {result}")
                success_count += 1

            except AttributeError as e:
                print(f"✗ {func_name:45} | {description:30} | 函数不存在: {e}")
                missing_count += 1
                missing_functions.append(func_name)
            except Exception as e:
                print(f"✗ {func_name:45} | {description:30} | 调用失败: {e}")
                fail_count += 1

        print("\n" + "="*80)
        print("测试完成")
        print("="*80)
        print(f"总计: {len(functions_to_test)} 个函数")
        print(f"成功: {success_count} 个")
        print(f"失败: {fail_count} 个")
        print(f"缺失: {missing_count} 个")

        if missing_functions:
            print("\n缺失的函数列表:")
            for func in missing_functions:
                print(f"  - {func}")

    except Exception as e:
        print(f"加载 DLL 失败: {e}")

def test_dll_functions_with_empty_strings():
    """验证每个算法接口传入空字符串参数时算法不会崩溃

    对包含字符串参数的接口，将所有字符串参数替换为空字符串("")，
    非字符串参数保持原值，调用后只要不抛出异常即视为"未崩溃"。
    """
    dll_path = DLL_PATH

    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")

        functions_to_test = _get_functions_to_test()

        print("="*80)
        print("开始测试空字符串参数场景(验证算法不崩溃)...")
        print("="*80)

        success_count = 0
        crash_count = 0
        missing_count = 0
        skipped_count = 0
        crash_functions = []

        for func_name, argtypes, restype, args, description in functions_to_test:
            # 仅测试包含字符串参数的接口
            has_string_param = any(isinstance(arg, str) for arg in args)
            if not has_string_param:
                print(f"- {func_name:45} | {description:30} | 跳过(无字符串参数)")
                skipped_count += 1
                continue

            try:
                # 获取函数
                func = getattr(dll, func_name)

                # 设置参数类型和返回类型
                if argtypes:
                    func.argtypes = argtypes
                if restype:
                    func.restype = restype

                # 将所有字符串参数替换为空字符串，非字符串参数保持原值
                c_args = tuple(_to_cstr("") if isinstance(arg, str) else arg for arg in args)

                # 调用函数
                result = func(*c_args)

                # 处理返回值
                if restype == C_STR:
                    result = _from_cstr(result)

                print(f"✓ {func_name:45} | {description:30} | 返回值: {result} (未崩溃)")
                success_count += 1

            except AttributeError as e:
                print(f"✗ {func_name:45} | {description:30} | 函数不存在: {e}")
                missing_count += 1
            except Exception as e:
                print(f"✗ {func_name:45} | {description:30} | 调用崩溃: {e}")
                crash_count += 1
                crash_functions.append((func_name, str(e)))

        print("\n" + "="*80)
        print("空字符串参数测试完成")
        print("="*80)
        print(f"总计: {len(functions_to_test)} 个函数")
        print(f"未崩溃: {success_count} 个")
        print(f"崩溃: {crash_count} 个")
        print(f"缺失: {missing_count} 个")
        print(f"跳过(无字符串参数): {skipped_count} 个")

        if crash_functions:
            print("\n崩溃的函数列表:")
            for func, err in crash_functions:
                print(f"  - {func}: {err}")

    except Exception as e:
        print(f"加载 DLL 失败: {e}")

if __name__ == "__main__":
    test_dll_functions()
    print("\n")
    test_dll_functions_with_empty_strings()
