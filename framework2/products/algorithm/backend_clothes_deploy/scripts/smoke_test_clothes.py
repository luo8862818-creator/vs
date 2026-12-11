# -*- coding: utf-8 -*-
"""独立冒烟脚本：不依赖 pytest，直接连 Calorie gRPC 服务跑核心链路。

用法：
    python smoke_test_clothes.py                 # 默认 127.0.0.1:50051
    python smoke_test_clothes.py 127.0.0.1:50051

覆盖（对齐提测单 AGLW-1/2/3/5/8 最小链路）：
    GetVersion → InitAlg → AddData → GetCalories/GetSteps →
    InitSleepAlg → AddSleepStage → GetSleepInfo → ClearSleepAlg →
    MattressAddData → MattressGetHeartRate → MattressClearData
退出码 0=全过，1=有失败。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.api.calorie_grpc_api import get_calorie_api
from core.business.calorie_biz import CalorieBusiness
from core.model.calorie_model import IntData

ADDR = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1:50051"
USER = "smoke_user"
MAC = "AA:BB:CC:DD:EE:FF"
BASE = int(time.time() // 60 * 60 * 1000)

results = []


def step(name, fn):
    try:
        d = fn()
        results.append((name, True, str(d)))
        print("[PASS] %-28s -> %s" % (name, d))
    except Exception as e:
        results.append((name, False, "%s: %s" % (type(e).__name__, e)))
        print("[FAIL] %-28s -> %s: %s" % (name, type(e).__name__, e))


def main():
    print("=== Calorie 服务冒烟 @ %s ===" % ADDR)
    biz = CalorieBusiness(get_calorie_api(addr=ADDR), mac=MAC)

    step("GetVersion", lambda: biz.api.get_version())
    step("InitAlg", lambda: biz.init_alg(USER))
    step("AddData", lambda: biz.add_data(USER, BASE, steps=100, intensity=10))
    step("GetCalories", lambda: biz.get(USER, "get_calories"))
    step("GetSteps", lambda: biz.get(USER, "get_steps"))

    step("InitSleepAlg", lambda: biz.init_sleep(USER))
    for i, stage in enumerate([1, 2, 3, 2, 1]):
        step("AddSleepStage[%d]" % i,
             lambda i=i, s=stage: biz.add_sleep_stage(
                 USER, BASE + i * 600000, 600000, s, temp=36.5))
    step("GetSleepInfo", lambda: biz.get_sleep(USER))
    step("ClearSleepAlg", lambda: biz.clear_sleep(USER))

    step("MattressAddData", lambda: biz.mattress_add_data(USER, BASE))
    step("MattressGetHeartRate",
         lambda: IntData(biz.api.mattress_get_heart_rate(USER, BASE)))
    step("MattressClearData",
         lambda: IntData(biz.api.mattress_clear_data(USER, -1)))

    passed = sum(1 for _, ok, _ in results if ok)
    print("\n=== 冒烟结果: %d/%d 通过 ===" % (passed, len(results)))
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
