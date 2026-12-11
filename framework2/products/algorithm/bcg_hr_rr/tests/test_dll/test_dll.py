# -*- coding: utf-8 -*-
"""
简单测试 vs_dll_api.dll 接口
1.底层裸dll遍历测试，检查导出函数、参数调用
2.上层VSAlgorithmApi封装层专项测试，获取解析后真实版本号
"""
import ctypes
from ctypes import cdll, c_char_p, c_int, c_longlong, c_float, POINTER, byref
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 导入上层封装类
from core.api.vs_dll_api import VSAlgorithmApi
# DLL路径统一取自 core/api/dll_config.py
from core.api.dll_config import DLL_PATH

# 定义类型别名
C_STR = c_char_p
C_INT = c_int
C_LL = c_longlong
C_FLOAT = c_float
FTR_PRECISION = C_FLOAT  # 算法运算精度类型, 对齐文档配置参数 FTR_PRECISION


def _to_cstr(text):
    if not isinstance(text, str):
        return text
    return text.encode("utf-8")


def _from_cstr(c_str):
    if not c_str:
        return ""
    return c_str.decode("utf-8")


def test_raw_dll_functions():
    """底层裸DLL原始接口遍历测试"""
    dll_path = DLL_PATH

    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")

        # HRV结果输出缓冲区: float数组, 长度>=8
        _hrv_buf = (C_FLOAT * 8)()
        # 版本号输出缓冲区: char数组, 长度>=20
        _ver_buf = ctypes.create_string_buffer(20)

        functions_to_test = [
            # (函数名, 参数类型列表, 返回类型, 测试参数, 描述)
            # 1.1.1 获取算法版本号
            ("vs_getBcgVersionAPI", [C_STR, C_INT], C_INT, (_ver_buf, 20), "获取算法版本号"),
            # 1.1.2 心率BCG数据传入
            ("setHeartRateDataAPI", [FTR_PRECISION], C_INT, (0.0,), "心率BCG数据传入"),
            # 1.1.3 呼吸BCG数据传入
            ("setRespRateDataAPI", [FTR_PRECISION], C_INT, (0.0,), "呼吸BCG数据传入"),
            # 1.1.4 心率BCG增益挡位传入
            ("setHrAlgGainAPI", [C_INT], C_INT, (1,), "心率BCG增益挡位传入"),
            # 1.1.5 呼吸BCG增益挡位传入
            ("setRespAlgGainAPI", [C_INT], C_INT, (1,), "呼吸BCG增益挡位传入"),
            # 1.1.6 设备类型值传入
            ("setBcgAlgDeviceTypeAPI", [C_INT], C_INT, (0,), "设备类型值传入"),
            # 1.1.7 算法初始化
            ("initBcgAlgAPI", [], C_INT, (), "算法初始化"),
            # 1.1.8 获取心率BCG算法计算的活动状态
            ("getBcgStatusAPI", [], C_INT, (), "获取心率BCG活动状态"),
            # 1.1.9 获取呼吸BCG算法计算的活动状态
            ("getRespStatusAPI", [], C_INT, (), "获取呼吸BCG活动状态"),
            # 1.1.10 获取心率计算结果
            ("getHearRateAPI", [], FTR_PRECISION, (), "获取心率计算结果"),
            # 1.1.11 获取呼吸计算结果
            ("getRespRateAPI", [], C_INT, (), "获取呼吸计算结果"),
            # 1.1.12 获取心率BCG数据增益挡位
            ("getHrAlgGainAPI", [], C_INT, (), "获取心率BCG增益挡位"),
            # 1.1.13 获取呼吸BCG数据增益挡位
            ("getRespAlgGainAPI", [], C_INT, (), "获取呼吸BCG增益挡位"),
            # 1.1.14 获取当前心率BCG数据的信号质量值
            ("getBcgQualityAPI", [], FTR_PRECISION, (), "获取信号质量值"),
            # 1.1.15 获取设备类型值
            ("getBcgAlgDeviceTypeAPI", [], C_INT, (), "获取设备类型值"),
            # 1.1.16 获取HRV计算结果
            ("getBcgHrvResultAPI", [POINTER(C_FLOAT)], C_INT, (_hrv_buf,), "获取HRV计算结果"),
            # 1.1.17 获取睡眠分期结果
            ("getSleepStageAPI", [], C_INT, (), "获取睡眠分期结果"),
            # 1.1.18 获取收缩压计算结果
            ("getBpAlgSbpAPI", [], C_INT, (), "获取收缩压计算结果"),
            # 1.1.19 获取舒张压计算结果
            ("getBpAlgDbpAPI", [], C_INT, (), "获取舒张压计算结果"),
            # 1.1.20 用于判断运动状态的数据传入
            ("setRawBcgData", [FTR_PRECISION], C_INT, (0.0,), "运动状态原始BCG数据传入"),
            # 配置参数设置接口 (文档配置参数项)
            ("setBcgAlgParamsAPI", [C_INT, C_FLOAT], C_INT, (1, 0.5), "算法参数配置"),
        ]

        print("=" * 80)
        print("【底层原始DLL接口测试】")
        print("=" * 80)

        success_count = 0
        fail_count = 0
        missing_count = 0
        missing_functions = []

        for func_name, argtypes, restype, args, description in functions_to_test:
            try:
                func = getattr(dll, func_name)
                if argtypes:
                    func.argtypes = argtypes
                if restype:
                    func.restype = restype

                c_args = tuple(_to_cstr(arg) if isinstance(arg, str) else arg for arg in args)
                ret_code = func(*c_args)

                business_result = ret_code
                # 特殊处理版本号接口：输出在传入buffer，不在return值
                if func_name == "vs_getBcgVersionAPI":
                    ver_buf = args[0]
                    raw_bytes = ver_buf.value
                    try:
                        business_result = raw_bytes.decode("utf-8") if raw_bytes else "empty"
                    except UnicodeDecodeError:
                        business_result = repr(raw_bytes)

                if restype == C_STR:
                    business_result = _from_cstr(business_result)

                print(f"✓ {func_name:45} | {description:30} | 业务输出:{business_result:<25} | dll返回码:{ret_code}")
                success_count += 1

            except AttributeError as e:
                print(f"✗ {func_name:45} | {description:30} | 函数不存在: {e}")
                missing_count += 1
                missing_functions.append(func_name)
            except Exception as e:
                print(f"✗ {func_name:45} | {description:30} | 调用失败: {e}")
                fail_count += 1

        print("\n" + "=" * 80)
        print("底层DLL测试完成")
        print(f"总计: {len(functions_to_test)} 个函数 | 成功:{success_count} | 失败:{fail_count} | 缺失:{missing_count}")
        print("=" * 80)

        if missing_functions:
            print("\n缺失的函数列表:")
            for func in missing_functions:
                print(f"  - {func}")

    except Exception as e:
        print(f"加载 DLL 失败: {e}")


def test_api_wrapper():
    """上层VSAlgorithmApi封装层专项测试"""
    print("\n" + "=" * 80)
    print("【上层封装 VSAlgorithmApi 测试】")
    print("=" * 80)

    try:
        api = VSAlgorithmApi()
    except Exception as e:
        print(f"封装初始化失败: {e}")
        return

    if getattr(api, "_missing_funcs", None):
        print(f"注册阶段缺失DLL函数: {api._missing_funcs}")
    else:
        print("注册阶段DLL函数齐全")

    # 版本号接口: 结果在传入buffer中, 封装层已完成解析
    try:
        ver_str, ver_ret = api.vs_getBcgVersionAPI()
        print(f"✓ {'vs_getBcgVersionAPI':45} | {'获取并解析算法版本号':30} | 业务输出:{ver_str:<25} | dll返回码:{ver_ret}")
    except Exception as e:
        print(f"✗ {'vs_getBcgVersionAPI':45} | {'获取并解析算法版本号':30} | 调用失败: {e}")

    # HRV结果输出缓冲区: float数组, 长度>=8
    _hrv_buf = (C_FLOAT * 8)()

    wrapper_cases = [
        # (封装方法名, 参数, 描述)
        ("initBcgAlgAPI", (), "算法初始化"),
        ("setBcgAlgDeviceTypeAPI", (0,), "设备类型值传入"),
        ("setHrAlgGainAPI", (1,), "心率BCG增益挡位传入"),
        ("setRespAlgGainAPI", (1,), "呼吸BCG增益挡位传入"),
        ("setHeartRateDataAPI", (0.0,), "心率BCG数据传入"),
        ("setRespRateDataAPI", (0.0,), "呼吸BCG数据传入"),
        # 1.1.20 用于判断运动状态的数据传入
        ("setRawBcgData", (0.0,), "运动状态原始BCG数据传入"),
        ("getBcgStatusAPI", (), "获取心率BCG活动状态"),
        ("getRespStatusAPI", (), "获取呼吸BCG活动状态"),
        ("getHearRateAPI", (), "获取心率计算结果"),
        ("getRespRateAPI", (), "获取呼吸计算结果"),
        ("getHrAlgGainAPI", (), "获取心率BCG增益挡位"),
        ("getRespAlgGainAPI", (), "获取呼吸BCG增益挡位"),
        ("getBcgQualityAPI", (), "获取信号质量值"),
        ("getBcgAlgDeviceTypeAPI", (), "获取设备类型值"),
        ("setBcgAlgParamsAPI", (1, 0.5), "算法参数配置"),
        ("getBcgHrvResultAPI", (_hrv_buf,), "获取HRV计算结果"),
        ("getSleepStageAPI", (), "获取睡眠分期结果"),
        ("getBpAlgSbpAPI", (), "获取收缩压计算结果"),
        ("getBpAlgDbpAPI", (), "获取舒张压计算结果"),
    ]

    success_count = 0
    fail_count = 0

    for method_name, args, description in wrapper_cases:
        try:
            ret = getattr(api, method_name)(*args)
            print(f"✓ {method_name:45} | {description:30} | 业务输出:{ret:<25} | dll返回码:{ret}")
            success_count += 1
        except AttributeError as e:
            print(f"✗ {method_name:45} | {description:30} | 封装/DLL函数不存在: {e}")
            fail_count += 1
        except Exception as e:
            print(f"✗ {method_name:45} | {description:30} | 调用失败: {e}")
            fail_count += 1

    print("\n" + "=" * 80)
    print("上层封装测试完成")
    print(f"总计: {len(wrapper_cases)} 项 | 成功:{success_count} | 失败:{fail_count}")
    print("=" * 80)

if __name__ == "__main__":
    # 先跑底层原始dll巡检
    test_raw_dll_functions()
    # 再跑上层封装测试
    test_api_wrapper()
