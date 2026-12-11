# -*- coding: utf-8 -*-
"""
简单测试 vs_dll_api.dll 接口
测试所有文档注册的接口（vs_xxx 风格），包括不存在的函数以暴露问题

DLL: libstatus_alg_v1.2.24.dll
文档: 服装算法接口文档说明-python.pdf (1.2.1 ~ 1.2.14)
"""
import ctypes
from ctypes import cdll, c_char, c_int, c_float, POINTER
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 定义类型别名
C_INT = c_int
C_FLOAT = c_float
C_CHAR_PTR = POINTER(c_char)


def _get_functions_to_test():
    """返回要测试的函数列表
    格式: (函数名, 参数类型列表, 返回类型, 测试参数, 描述)
    """
    version_buf = (c_char * 100)()
    return [
        ("vs_get_version", [C_CHAR_PTR, C_INT], C_INT, (version_buf, 100), "获取算法版本号"),
        ("vs_init_alg", [], None, (), "初始化算法"),
        ("vs_send_data", [C_INT, C_INT, C_INT], C_INT, (0, 0, 0), "添加加速度数据"),
        ("vs_set_temp", [C_FLOAT], C_INT, (36.5,), "传入温度"),
        ("vs_set_humi", [C_INT], C_INT, (50,), "传入湿度"),
        ("vs_get_status", [], C_INT, (), "获取运动状态"),
        ("vs_set_sample_rate", [C_FLOAT], C_INT, (10.0,), "设置采样率"),
        ("vs_get_lie_status", [], C_INT, (), "获取躺姿"),
        ("vs_get_sleep_turn_over_times", [], C_INT, (), "获取翻身次数"),
        ("vs_get_steps", [], C_INT, (), "获取运动量"),
        ("vs_get_step_intensity", [], C_INT, (), "获取运动强度"),
        ("vs_get_step_realtime_intensity", [], C_INT, (), "获取实时运动强度"),
        ("vs_set_level", [C_INT], None, (5,), "设置跌倒灵敏度等级"),
        ("vs_get_fall_impact_force", [], C_INT, (), "获取跌倒时的冲击力"),
        # 未文档化扩展接口（无参 getter，零数据调用不崩溃）
        ("vs_get_fatigue_index", [], C_INT, (), "获取疲劳指数"),
        ("vs_get_pressure_index", [], C_INT, (), "获取压力指数"),
        ("vs_get_calorie", [], C_INT, (), "获取卡路里消耗"),
        ("vs_get_clothes_status", [], C_INT, (), "获取衣服穿着状态"),
    ]


def test_dll_functions():
    dll_path = "./libs/libstatus_alg_v1.2.24.dll"

    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")

        functions_to_test = _get_functions_to_test()

        print("=" * 80)
        print("开始测试各个接口...")
        print("=" * 80)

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
                if restype is not None:
                    func.restype = restype

                # 调用函数
                result = func(*args)

                # vs_get_version 成功时额外打印版本号
                extra = ""
                if func_name == "vs_get_version" and result == 0:
                    buf_val = args[0].value
                    if buf_val:
                        extra = f", 版本: {buf_val.decode('utf-8', errors='ignore')}"

                print(f"✓ {func_name:35} | {description:20} | 返回值: {result}{extra}")
                success_count += 1

            except AttributeError as e:
                print(f"✗ {func_name:35} | {description:20} | 函数不存在: {e}")
                missing_count += 1
                missing_functions.append(func_name)
            except Exception as e:
                print(f"✗ {func_name:35} | {description:20} | 调用失败: {e}")
                fail_count += 1

        print("\n" + "=" * 80)
        print("测试完成")
        print("=" * 80)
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


def test_dll_functions_with_zero_values():
    """验证每个算法接口传入零值参数时算法不会崩溃

    对包含数值参数的接口，将所有数值参数替换为 0，
    无参数接口保持原样调用，调用后只要不抛出异常即视为"未崩溃"。
    （状态算法 DLL 接口无字符串参数，故以零值替代原空字符串测试）
    """
    dll_path = "./libs/libstatus_alg_v1.2.24.dll"

    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")

        functions_to_test = _get_functions_to_test()

        print("=" * 80)
        print("开始测试零值参数场景(验证算法不崩溃)...")
        print("=" * 80)

        success_count = 0
        crash_count = 0
        missing_count = 0
        skipped_count = 0
        crash_functions = []

        for func_name, argtypes, restype, args, description in functions_to_test:
            # 仅测试包含数值参数的接口
            has_value_param = any(isinstance(arg, (int, float)) for arg in args)
            if not has_value_param:
                print(f"- {func_name:35} | {description:20} | 跳过(无数值参数)")
                skipped_count += 1
                continue

            try:
                # 获取函数
                func = getattr(dll, func_name)

                # 设置参数类型和返回类型
                if argtypes:
                    func.argtypes = argtypes
                if restype is not None:
                    func.restype = restype

                # 将所有数值参数替换为 0，缓冲区等非数值参数保持原样
                c_args = tuple(0 if isinstance(arg, (int, float)) else arg for arg in args)

                # 调用函数
                result = func(*c_args)

                print(f"✓ {func_name:35} | {description:20} | 返回值: {result} (未崩溃)")
                success_count += 1

            except AttributeError as e:
                print(f"✗ {func_name:35} | {description:20} | 函数不存在: {e}")
                missing_count += 1
            except Exception as e:
                print(f"✗ {func_name:35} | {description:20} | 调用崩溃: {e}")
                crash_count += 1
                crash_functions.append((func_name, str(e)))

        print("\n" + "=" * 80)
        print("零值参数测试完成")
        print("=" * 80)
        print(f"总计: {len(functions_to_test)} 个函数")
        print(f"未崩溃: {success_count} 个")
        print(f"崩溃: {crash_count} 个")
        print(f"缺失: {missing_count} 个")
        print(f"跳过(无数值参数): {skipped_count} 个")

        if crash_functions:
            print("\n崩溃的函数列表:")
            for func, err in crash_functions:
                print(f"  - {func}: {err}")

    except Exception as e:
        print(f"加载 DLL 失败: {e}")


if __name__ == "__main__":
    test_dll_functions()
    print("\n")
    test_dll_functions_with_zero_values()
