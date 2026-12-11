# -*- coding: utf-8 -*-
"""
单独测试三个睡眠信息接口在传入控制字符字符串时是否崩溃
- vsCalorieGetSleepInfoAPI
- vsCalorieGetSleepInfoForSC01API
- vsCalorieGetSleepInfoForMattressAPI

之前崩溃原因: 第二个参数 POINTER 传了 None(NULL), DLL写入0x0地址导致 access violation
本脚本使用合法 SleepInfo 缓冲区(byref), 仅验证字符串参数含控制字符时的崩溃情况
"""
import os
import sys
from ctypes import cdll, c_char_p, c_int, POINTER, byref

# 添加项目根目录到路径
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, PROJECT_ROOT)

from core.api.dll_structs import SleepInfo
from core.api.dll_config import DLL_PATH  # 全局统一DLL路径配置(core/api)

C_STR = c_char_p
C_INT = c_int


def _to_cstr(text):
    """字符串转C字符串(bytes), 已是bytes则原样返回"""
    if isinstance(text, bytes):
        return text
    return text.encode("utf-8", errors="ignore")


# 控制字符字符串测试用例: (描述, 字符串)
# 注意: c_char_p 为C字符串(以 \x00 结尾), 含 \x00 的串会被截断, 仅 \x00 之后的可见/非空字符被丢弃
CONTROL_CHAR_CASES = [
    ("空字符串", ""),
    ("单NULL字节", "\x00"),
    ("TAB(0x09)", "\t"),
    ("LF换行(0x0a)", "\n"),
    ("CR回车(0x0d)", "\r"),
    ("CRLF", "\r\n"),
    ("SOH(0x01)", "\x01"),
    ("STX(0x02)", "\x02"),
    ("ETX(0x03)", "\x03"),
    ("ESC(0x1b)", "\x1b"),
    ("DEL(0x7f)", "\x7f"),
    ("BS退格(0x08)", "\x08"),
    ("VT垂直制表(0x0b)", "\x0b"),
    ("FF换页(0x0c)", "\x0c"),
    ("混合控制符", "\x01\x02\x03\x04\x05"),
    ("控制符+可见字符", "\x01abc\x02"),
    ("前导NULL+可见字符", "\x00abc"),
    ("可见字符+嵌入NULL", "abc\x00def"),
    ("全控制符串(0x01-0x1f)", "".join(chr(i) for i in range(1, 0x20))),
]


def test_sleep_info_with_control_chars():
    dll_path = DLL_PATH
    if not os.path.exists(dll_path):
        print(f"错误: DLL文件不存在 - {dll_path}")
        return

    try:
        dll = cdll.LoadLibrary(dll_path)
        print(f"成功加载 DLL: {dll_path}\n")
    except Exception as e:
        print(f"加载 DLL 失败: {e}")
        return

    funcs = [
        ("vsCalorieGetSleepInfoAPI", "获取睡眠综合信息"),
        ("vsCalorieGetSleepInfoForSC01API", "获取睡眠信息(SC01)"),
        ("vsCalorieGetSleepInfoForMattressAPI", "获取睡眠信息(床垫)"),
    ]

    print("=" * 110)
    print("单独测试三个睡眠信息接口传入控制字符字符串是否崩溃")
    print("说明: 使用合法 SleepInfo 缓冲区(byref), 仅验证字符串参数(控制符)的健壮性")
    print("注意: c_char_p 为C字符串(以\\x00结尾), 含\\x00的串会被截断")
    print("=" * 110)

    total = 0
    crash_count = 0
    ok_count = 0
    crash_list = []

    for func_name, desc in funcs:
        print(f"\n--- {func_name} ({desc}) ---")
        try:
            func = getattr(dll, func_name)
        except AttributeError:
            print(f"  ✗ 函数不存在, 跳过")
            continue

        # 设置正确的参数类型: [C_STR, POINTER(SleepInfo)]
        func.argtypes = [C_STR, POINTER(SleepInfo)]
        func.restype = C_INT

        for case_desc, username in CONTROL_CHAR_CASES:
            total += 1
            raw = _to_cstr(username)
            try:
                info = SleepInfo()
                result = func(raw, byref(info))
                print(f"  ✓ {case_desc:25} | 传入={raw!r:35} | 返回={result} (未崩溃)")
                ok_count += 1
            except Exception as e:
                crash_count += 1
                crash_list.append((func_name, case_desc, str(e)))
                print(f"  ✗ {case_desc:25} | 传入={raw!r:35} | 调用崩溃: {e}")

    print("\n" + "=" * 110)
    print("控制字符字符串测试完成")
    print("=" * 110)
    print(f"总计: {total} 次调用")
    print(f"未崩溃: {ok_count} 次")
    print(f"崩溃: {crash_count} 次")
    if crash_list:
        print("\n崩溃详情:")
        for fn, cd_, err in crash_list:
            print(f"  - {fn} | {cd_}: {err}")


if __name__ == "__main__":
    test_sleep_info_with_control_chars()
