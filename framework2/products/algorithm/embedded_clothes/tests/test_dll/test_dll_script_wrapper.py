# -*- coding: utf-8 -*-
"""
把 tests/test_dll 下不被 pytest 直接收集的普通脚本执行结果纳入 Allure 报告。

背景:
  - test_interface_boundary.py 本身就是 pytest 用例, 由 pytest 直接收集并写入 allure-results。
  - test_dll.py 下的两个 test_* 冒烟函数也会被 pytest 直接收集。
  - audit_dll_vs_doc.py 是独立审计脚本(以 sys.exit 返回退出码), 不会被 pytest 收集,
    这里用一个 pytest 用例以子进程方式运行它, 把完整输出挂到 Allure 附件,
    并按退出码映射 Allure 状态:
        0 = DLL 与文档一致        -> PASSED
        1 = 存在差异(预期内 DLL 侧问题) -> XFAIL
        2 = 脚本/环境错误(如 DLL 或封装文件缺失) -> FAILED

说明:
  - 子进程 cwd 固定为项目根目录, 与 run_all_and_log.py 的运行口径一致。
  - 不改动被包装脚本本身, 原有命令行/日志行为保持不变。
"""
import os
import subprocess
import sys

import allure
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
TEST_DIR = os.path.join(PROJECT_ROOT, "tests", "test_dll")


def _run_script(script_name):
    """以子进程运行指定脚本, 返回 (退出码, 合并后的 stdout+stderr 文本)。"""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proc = subprocess.run(
        [sys.executable, os.path.join(TEST_DIR, script_name)],
        cwd=PROJECT_ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    out = proc.stdout.decode("utf-8", errors="replace")
    return proc.returncode, out


@allure.feature("DLL 契约层")
@allure.story("文档一致性审计")
def test_audit_dll_vs_doc():
    """运行 audit_dll_vs_doc.py, 结果写入 Allure。"""
    rc, out = _run_script("audit_dll_vs_doc.py")
    allure.attach(
        out,
        name="audit_dll_vs_doc 完整输出",
        attachment_type=allure.attachment_type.TEXT,
    )

    if rc == 2:
        pytest.fail(f"审计脚本执行失败(退出码 2, 通常为 DLL 或封装文件缺失):\n{out}")
    if rc == 1:
        # 文档说明: 退出码 1 = 检测到 DLL 与文档差异, 属预期内的 DLL 侧问题, 按 xfail 展示
        pytest.xfail(f"DLL 与文档存在差异(审计退出码 1, 预期内 DLL 侧问题):\n{out}")

    assert rc == 0, f"审计退出码异常: {rc}\n{out}"
