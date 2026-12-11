# -*- coding: utf-8 -*-
"""并发与多用户隔离用例（提测单 AGLW-12）。

验证：
- 多线程（默认 10）并发调用卡路里上报/查询 + 床垫实时，不崩溃、不死锁；
- 每个线程用独立 username，结果互不污染；
- 异常/清理后服务仍可继续处理新请求。

线程数梯度可通过环境变量 CONC_THREADS 调（10/50/100）。
长稳（30 分钟持续喂入）由独立脚本/手工执行，这里只做分钟级冒烟。
"""
import os
import sys
import threading
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))

from core.business import biz

ADDR = os.environ.get("CLOTHES_ADDR", "127.0.0.1:50051")
THREADS = int(os.environ.get("CONC_THREADS", "10"))
ROUNDS = int(os.environ.get("CONC_ROUNDS", "20"))


def _one_user(uid: int, errors: list):
    """单用户高频：init→add_data→get_steps，循环 ROUNDS 轮。"""
    try:
        user = "conc_user_%d" % uid
        biz.use_calorie.init_alg(user)
        base = int(time.time() // 60 * 60 * 1000)
        for i in range(ROUNDS):
            ts = base + (i + 1) * 60000
            biz.use_calorie.add_data(user, ts, steps=10, intensity=1,
                                     humi=50, temp=36.5)
            d = biz.use_calorie.get_steps(user)
            assert d.value >= 0, "用户 %s get_steps 返回 %d" % (user, d.value)
            # 床垫实时混入
            biz.use_mattress_data.add_data(user, ts, hr=70, resp=16, quality=80)
            hr = biz.use_mattress_data.get_heartrate(user, ts)
            assert hr.value == 70, "用户 %s 床垫心率=%d 不等于写入 70" % (user, hr.value)
            biz.use_mattress_data.clear_data(user, -1)
        biz.use_calorie.clear_data(user, -1)
    except Exception as e:  # noqa: BLE001
        errors.append("user %d: %s: %s" % (uid, type(e).__name__, e))


@pytest.mark.concurrent
def test_concurrent_multi_user():
    """N 线程 × M 轮，独立 username，结果互不污染。"""
    threads = []
    errors = []
    for i in range(THREADS):
        t = threading.Thread(target=_one_user, args=(i, errors), daemon=True)
        threads.append(t)
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    alive = [t for t in threads if t.is_alive()]
    assert not alive, "%d 个线程超时未退出（疑似死锁）" % len(alive)
    assert not errors, "并发错误：\n" + "\n".join(errors)
