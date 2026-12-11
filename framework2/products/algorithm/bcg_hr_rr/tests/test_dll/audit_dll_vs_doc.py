# -*- coding: utf-8 -*-
"""
DLL 导出 vs 接口文档 一致性审计(无外部依赖, 纯标准库)

持续比对 libs 下当前配置的算法DLL(路径见根目录 dll_config.py) 实际导出函数 与 接口文档(BCG算法接口文档说明20261008.docx)
的封装实现, 暴露 DLL 侧实际问题:
  ① 文档有 / DLL 未导出   -> DLL 缺失实现(封装注册后在 _missing_funcs 报告)
  ② DLL 导出 / 文档无     -> DLL 多余或未文档化函数
  ③ 近似拼写差异(距离=1) -> 疑似 typo, 需人工确认

文档函数集来源:
  core/api/vs_dll_api.py 中 VSAlgorithmApi._register_all_funcs 注册的全部函数
  (该封装严格按 BCG算法接口文档说明20261008.docx 1.1.1~1.1.20 注册; 若文档更新, 需先同步该封装再跑本审计)

用法:
  python tests/test_dll/audit_dll_vs_doc.py

退出码:
  0 = DLL 与文档一致
  1 = 存在差异(见输出)
"""
import os
import re
import struct
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, PROJECT_ROOT)
# DLL路径统一取自 core/api/dll_config.py
from core.api.dll_config import DLL_PATH
WRAPPER_PATH = os.path.join(PROJECT_ROOT, "core", "api", "vs_dll_api.py")

# 文档函数名样式: 以 API 结尾(BCG算法接口命名规范)
API_NAME_RE = re.compile(r'[A-Za-z0-9_]+API')
# 封装注册行: _register_func(dll, "函数名", ...)
REGISTER_RE = re.compile(r'_register_func\(\s*dll,\s*"([A-Za-z0-9_]+)"')


def get_documented_functions():
    """从严格按PDF封装的 vs_dll_api.py 提取全部文档函数名"""
    with open(WRAPPER_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    names = set(REGISTER_RE.findall(src))
    if not names:
        raise RuntimeError(f"未能从 {WRAPPER_PATH} 提取到任何注册函数, 请检查封装格式")
    return names


def get_dll_exports():
    """解析 PE 导出表, 返回全部 vs*API 风格的导出函数名"""
    with open(DLL_PATH, "rb") as f:
        data = f.read()

    # PE 头
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    if data[e_lfanew:e_lfanew + 4] != b"PE\x00\x00":
        raise RuntimeError("非 PE 文件")
    coff = e_lfanew + 4
    num_sections = struct.unpack_from("<H", data, coff + 2)[0]
    opt_size = struct.unpack_from("<H", data, coff + 16)[0]
    opt_hdr = coff + 20
    magic = struct.unpack_from("<H", data, opt_hdr)[0]
    # 导出表数据目录: PE32=96, PE32+=112
    dd_off = opt_hdr + (112 if magic == 0x20b else 96)
    exp_rva, _ = struct.unpack_from("<II", data, dd_off)

    # 节表
    sec_off = opt_hdr + opt_size
    sections = []
    for i in range(num_sections):
        b = sec_off + i * 40
        # VirtualSize, VirtualAddress, SizeOfRawData, PointerToRawData
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", data, b + 8)
        sections.append((vaddr, vsize, raddr, rsize))

    def rva_to_off(rva):
        for vaddr, vsize, raddr, rsize in sections:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                return raddr + (rva - vaddr)
        return None

    # 导出目录
    base = rva_to_off(exp_rva)
    if base is None:
        raise RuntimeError("无法定位导出表")
    num_names = struct.unpack_from("<I", data, base + 0x18)[0]
    addr_names = struct.unpack_from("<I", data, base + 0x20)[0]
    off_names = rva_to_off(addr_names)
    if off_names is None:
        raise RuntimeError("无法定位导出名表")

    exports = []
    for i in range(num_names):
        nrva = struct.unpack_from("<I", data, off_names + i * 4)[0]
        noff = rva_to_off(nrva)
        if noff is None:
            continue
        end = data.find(b"\x00", noff)
        exports.append(data[noff:end].decode("ascii", "ignore"))

    # 仅保留对外 API 风格名(以 API 结尾, 过滤 C++ 名字改编等内部符号);
    # 文档中个别接口名不带 API 后缀(如 1.1.20 setRawBcgData), 按文档名一并保留
    doc_names = get_documented_functions()
    return {n for n in exports if re.fullmatch(r"[A-Za-z0-9_]+API", n) or n in doc_names}


def levenshtein(a, b):
    """计算编辑距离, 仅用于近邻(长度差<=1)判定, 超过直接返回大值"""
    if abs(len(a) - len(b)) > 1:
        return 99
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def main():
    if not os.path.exists(DLL_PATH):
        print(f"[ERROR] DLL 不存在: {DLL_PATH}")
        sys.exit(2)
    if not os.path.exists(WRAPPER_PATH):
        print(f"[ERROR] 封装文件不存在: {WRAPPER_PATH}")
        sys.exit(2)

    doc = get_documented_functions()
    dll = get_dll_exports()

    missing = sorted(doc - dll)      # ① 文档有/DLL无
    extra = sorted(dll - doc)        # ② DLL有/文档无
    common = sorted(doc & dll)

    print("=" * 90)
    print("DLL 导出 vs 接口文档 一致性审计")
    print("=" * 90)
    print(f"DLL : {DLL_PATH}")
    print(f"封装: {WRAPPER_PATH} (严格按BCG算法接口文档说明20261008.docx注册,作为文档函数集来源)")
    print(f"文档函数数: {len(doc)}    DLL导出API数: {len(dll)}    共有: {len(common)}")
    print()

    print("===== ① 文档有 / DLL未导出 (DLL缺失实现) =====")
    if missing:
        for n in missing:
            print(f"  - {n}")
    else:
        print("  (无)")

    print("\n===== ② DLL导出 / 文档无 (DLL多余或未文档化) =====")
    if extra:
        for n in extra:
            print(f"  - {n}")
    else:
        print("  (无)")

    print("\n===== ③ 近似拼写差异 (距离=1, 疑似typo, 需人工确认) =====")
    found = False
    for p in sorted(doc):
        for d in sorted(dll):
            if p != d and levenshtein(p, d) == 1:
                print(f"  文档: {p}  <->  DLL: {d}")
                found = True
    if not found:
        print("  (无)")

    print("\n" + "=" * 90)
    ok = (not missing) and (not extra)
    print(f"结论: {'一致 ✓' if ok else '存在差异 ✗ (见上, 属DLL侧问题, 非封装问题)'}")
    print("=" * 90)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
