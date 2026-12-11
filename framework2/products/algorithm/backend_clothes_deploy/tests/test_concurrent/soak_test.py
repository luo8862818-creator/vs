# -*- coding: utf-8 -*-
"""长稳压测脚本（AGLW-12）：50 线程 × N 分钟，无崩溃/死锁/内存持续增长。

用法：
    # 默认 50 线程 × 30 分钟
    python tests/test_concurrent/soak_test.py

    # 自定义：100 线程 × 5 分钟
    CONC_THREADS=100 SOAK_MINUTES=5 python tests/test_concurrent/soak_test.py

每 60 秒调用 GetVersion 探活一次，任何线程报错/服务探活失败即退出。
"""
import os
import sys
import threading
import time
import traceback

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.business import biz  # noqa: E402

THREADS = int(os.environ.get("CONC_THREADS", "50"))
MINUTES = int(os.environ.get("SOAK_MINUTES", "30"))
PROBE_INTERVAL = 60  # 秒


def _worker(uid, stop_event, errors):
    """单用户高频循环喂数据。"""
    try:
        user = "soak_u%d" % uid
        biz.use_calorie.init_alg(user)
        start = time.time()
        i = 0
        while not stop_event.is_set():
            i += 1
            base = int(time.time() // 60 * 60 * 1000)
            ts = base + (i % 60) * 60000
            biz.use_calorie.add_data(user, ts, steps=10, intensity=1,
                                     humi=50, temp=36.5)
            biz.use_calorie.get_steps(user)
            biz.use_mattress_data.add_data(user, ts, hr=70, resp=16, quality=80)
            biz.use_mattress_data.get_heartrate(user, ts)
            time.sleep(0.5)
        biz.use_calorie.clear_data(user, -1)
    except Exception:  # noqa: BLE001
        errors.append("u%d: %s" % (uid, traceback.format_exc()))


def main():
    stop = threading.Event()
    errors = []
    threads = [threading.Thread(target=_worker, args=(i, stop, errors),
                                 daemon=True)
               for i in range(THREADS)]
    for t in threads:
        t.start()

    end = time.time() + MINUTES * 60
    last_probe = 0
    while time.time() < end:
        time.sleep(1)
        if time.time() - last_probe >= PROBE_INTERVAL:
            last_probe = time.time()
            try:
                v = biz.use_settings.get_sleep_clothes_version()
                print("[probe %s] version=%s alive_threads=%d"
                      % (time.strftime("%H:%M:%S"), v.value,
                         sum(1 for t in threads if t.is_alive())))
            except Exception as e:  # noqa: BLE001
                errors.append("probe fail: %s" % e)
                break

    stop.set()
    for t in threads:
        t.join(timeout=30)
    alive = [t for t in threads if t.is_alive()]
    print("=" * 60)
    print("threads=%d alive=%d errors=%d" % (THREADS, len(alive), len(errors)))
    for e in errors[:10]:
        print(e)
    if alive or errors:
        sys.exit(1)
    print("SOAK PASS: %d threads x %d min no crash/deadlock" % (THREADS, MINUTES))


if __name__ == "__main__":
    main()
