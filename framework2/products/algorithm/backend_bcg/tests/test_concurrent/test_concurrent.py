# -*- coding: utf-8 -*-
"""BCG gRPC 服务多线程并发测试（VFLM-MT-1 ~ VFLM-MT-5）。

服务端线程池默认 16 workers，两把全局锁（_METRICS_LOCK / _WAVE_LOCK）
保护并发写入。本文件用 ThreadPoolExecutor 模拟多设备同时接入，
验证 session 隔离、并发安全性、以及同一 user_id 并发推送的稳定性。
"""
from __future__ import annotations

import os
import sys
import threading
import time
from concurrent import futures

import pytest

# test_concurrent/ 子目录 → 向上 3 级回到项目根（tests/test_concurrent → tests → backend_bcg）
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import conftest  # noqa: E402
from core.utils.bcg_util import (  # noqa: E402
    SAMPLE_ALGO,
    SAMPLE_HR_WAVE,
    SAMPLE_UNKNOWN,
    DEVICE_BCG_FS_DEFAULT,
)


# --------------------------------------------------------------------------
# 夹具：确保服务就绪（与 YAML 用例共用 conftest.ensure_server）
# --------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _bcg_service():
    conftest.ensure_server()
    yield


# --------------------------------------------------------------------------
# VFLM-MT-1：多 user_id 并发 SetFs + PushRawData + GetHrvResult
# --------------------------------------------------------------------------
def test_concurrent_different_users_independent():
    """10 个线程各用独立 user_id，并发推入 HR 波形，各自应独立出值。

    服务端每个 user_id 的 BCGRealtime 会话独立，并发时不能互相污染。
    """
    N_USERS = 10
    N_PUSH_PER_USER = 150   # ~150 * 0.39s ≈ 58.5s 数据，过预热窗

    def one_user(idx):
        biz = conftest._biz()
        uid = "mt1-%02d" % idx
        biz.set_fs(uid, DEVICE_BCG_FS_DEFAULT)
        for _ in range(N_PUSH_PER_USER):
            biz.api.push_raw_data(uid, SAMPLE_HR_WAVE)
        hrv = biz.get_hrv(uid)
        return idx, hrv

    with futures.ThreadPoolExecutor(max_workers=N_USERS) as ex:
        results = list(ex.map(one_user, range(N_USERS)))

    failed = [(i, h) for i, h in results if not h.ok]
    assert not failed, "并发 10 个独立 user_id 后有 %d 个未出值：%s" % (
        len(failed), [(i, h.message) for i, h in failed])

    bad_hr = [(i, h.hr_bpm) for i, h in results
              if not (20 <= h.hr_bpm <= 220)]  # 合成循环数据，用宽松范围
    assert not bad_hr, "并发后 hr_bpm 越界：%s" % bad_hr

    # 每个 user_id 应有自己的 t_end，且都推进了
    t_ends = [h.t_end for _, h in results]
    assert all(t > 0 for t in t_ends), "有 t_end 没推进：%s" % t_ends


# --------------------------------------------------------------------------
# VFLM-MT-2：混合信号并发——部分推 HR，部分只推 ALGO（无 HR）
# --------------------------------------------------------------------------
def test_concurrent_mixed_signal_types_isolation():
    """验证并发推不同信号类型时 session 隔离。

    A 类 5 个 user_id：推 HR + ALGO → 应出 HRV
    B 类 5 个 user_id：只推 ALGO → 不应出 HRV
    并发跑完后两类结果应明显不同，互不污染。
    """
    N_HR = 5
    N_ALGO_ONLY = 5
    N_PUSH = 150

    def hr_user(idx):
        biz = conftest._biz()
        uid = "mt2-hr-%02d" % idx
        biz.set_fs(uid, DEVICE_BCG_FS_DEFAULT)
        for _ in range(N_PUSH):
            biz.api.push_raw_data(uid, SAMPLE_HR_WAVE)
            biz.api.push_raw_data(uid, SAMPLE_ALGO)
        return idx, biz.get_hrv(uid), "hr"

    def algo_user(idx):
        biz = conftest._biz()
        uid = "mt2-algo-%02d" % idx
        biz.set_fs(uid, DEVICE_BCG_FS_DEFAULT)
        for _ in range(N_PUSH):
            biz.api.push_raw_data(uid, SAMPLE_ALGO)
        return idx, biz.get_hrv(uid), "algo"

    tasks = ([(hr_user, i) for i in range(N_HR)]
             + [(algo_user, i) for i in range(N_ALGO_ONLY)])
    with futures.ThreadPoolExecutor(max_workers=len(tasks)) as ex:
        futs = [ex.submit(fn, i) for fn, i in tasks]
        results = [f.result(timeout=120) for f in futs]

    hr_results = [(i, h) for i, h, t in results if t == "hr"]
    algo_results = [(i, h) for i, h, t in results if t == "algo"]

    hr_failed = [(i, h.message) for i, h in hr_results if not h.ok]
    assert not hr_failed, "HR user 并发后未出值：%s" % hr_failed

    algo_ok = [(i, h) for i, h in algo_results if h.ok]
    assert not algo_ok, \
        "仅推 ALGO 的 user_id 不应出 HRV，但并发后有 %d 个出值了：%s" % (
            len(algo_ok), [(i, h.hr_bpm) for i, h in algo_ok])


# --------------------------------------------------------------------------
# VFLM-MT-3：同一 user_id 被多个线程同时 PushRawData——不得崩溃
# --------------------------------------------------------------------------
def test_concurrent_same_user_id_safe():
    """多个线程同时对同一个 user_id 做 PushRawData + GetHrvResult。

    服务端 _WAVE_LOCK 保护，应该不抛异常、不崩溃。
    """
    UID = "mt3-same-user"
    conftest._biz().set_fs(UID, DEVICE_BCG_FS_DEFAULT)

    def worker():
        biz = conftest._biz()
        for _ in range(50):
            biz.api.push_raw_data(UID, SAMPLE_HR_WAVE)
        return biz.get_hrv(UID)

    with futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(worker) for _ in range(12)]
        results = [f.result(timeout=60) for f in futs]

    oks = [h.ok for h in results]
    assert any(oks), "同一 user_id 并发推送后至少应有一次 ok=true，实际全 False"

    final = results[-1]
    assert final.t_end > 0, "t_end 未推进，疑似并发踩踏导致数据丢失"


# --------------------------------------------------------------------------
# VFLM-MT-4：高并发压力下，单点 user_id 仍准确反映自身状态
# --------------------------------------------------------------------------
def test_concurrent_stress_single_user_accuracy():
    """20 个并发 user_id 压测的同时，target user_id 仍保持自己的会话独立。"""
    STRESS_N = 20
    TARGET_UID = "mt4-target"

    # 先把 target 单独 SetFs + 推够数据
    biz = conftest._biz()
    biz.set_fs(TARGET_UID, DEVICE_BCG_FS_DEFAULT)
    for _ in range(150):
        biz.api.push_raw_data(TARGET_UID, SAMPLE_HR_WAVE)
    baseline_t = biz.get_hrv(TARGET_UID).t_end
    assert baseline_t > 0, "并发前 target 就没出值，测试前提不成立"

    def stress_worker(idx):
        biz2 = conftest._biz()
        uid = "mt4-stress-%02d" % idx
        biz2.set_fs(uid, DEVICE_BCG_FS_DEFAULT)
        for _ in range(120):
            biz2.api.push_raw_data(uid, SAMPLE_HR_WAVE)

    with futures.ThreadPoolExecutor(max_workers=STRESS_N) as ex:
        list(ex.map(stress_worker, range(STRESS_N)))

    final = biz.get_hrv(TARGET_UID)
    assert final.t_end > 0, \
        "高并发压测后 target user 的 t_end 丢失：%.1f → %.1f" % (baseline_t, final.t_end)
    assert final.t_end >= baseline_t - 1.0, \
        "并发压测后 target t_end 被回退：%.1f → %.1f" % (baseline_t, final.t_end)


# --------------------------------------------------------------------------
# VFLM-MT-5：ensure_server / _biz() 多线程同时调用不崩
# --------------------------------------------------------------------------
def test_concurrent_ensure_server_idempotent():
    errors = []

    def one():
        try:
            conftest.ensure_server()
            b = conftest._biz()
            import grpc
            ch = grpc.insecure_channel(conftest.ADDR)
            grpc.channel_ready_future(ch).result(timeout=2.0)
            ch.close()
            return True
        except Exception as e:  # noqa: BLE001
            errors.append(str(e))
            return False

    with futures.ThreadPoolExecutor(max_workers=16) as ex:
        results = list(ex.map(lambda _: one(), range(16)))

    assert all(results), "并发 ensure_server 有失败：%s" % errors
