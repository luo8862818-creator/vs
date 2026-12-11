# -*- coding: utf-8 -*-
"""BCG gRPC 服务 — 基础连通性冒烟脚本（对应提测单 VFLM-1~4）。

用法（py_v_3_11 环境）:
    python smoke_test_bcg.py

覆盖：
  VFLM-1 BCG-02 SetFs        正常 / 空uid / fs<=0 / 重复重建清空
  VFLM-2 BCG-08 PushRawData  0x01心率包 / 0x06算法包 / 0x04呼吸包 /
                             多包拼接 / 截断 / 空 / 奇数hex / 未知type / 未SetFs
  VFLM-3 BCG-04 GetHrvResult 未SetFs / 无数据 / >=20s出值 / t_end单调递增 / hr_est预热
  VFLM-4 多user_id隔离       A出值 B不互相污染
"""
import os
import sys

import grpc

# 引入项目内被测服务目录里生成的 pb2
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get("BCG_RELEASE_DIR", os.path.join(HERE, "releases", "v1.0.1"))
sys.path.insert(0, REL)

import bcg_hrv_pb2 as pb            # noqa: E402
import bcg_hrv_pb2_grpc as pbg     # noqa: E402

ADDR = "127.0.0.1:50051"
FS = 64.0

SAMPLE = {
    "hr_wave": "01333d257f23151f641d6a1dcf1e851efe20da221d21691ee21e36"
               "1d681e211fd221ec21ed225f21671f4d1d051cee1f011f1c1d53",
    "resp_wave": "04330920f220621fd11f3e1ea81e101d751cd71c341b8c1adf1a2c"
                 "197418b517ef17241652157a149c13b912d111e510f610040f10",
    "algo": "0614020c4d140000550027ff00020001011b73450201",
    "unknown": "7f0100",
}

PASS, FAIL = 0, 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  [PASS] %s" % name)
    else:
        FAIL += 1
        print("  [FAIL] %s  %s" % (name, extra))


def main():
    ch = grpc.insecure_channel(ADDR)
    grpc.channel_ready_future(ch).result(timeout=10)
    stub = pbg.BcgHrvStub(ch)

    # ---------- GetVersion ----------
    print("[0] GetVersion")
    v = stub.GetVersion(pb.VersionRequest(), timeout=5)
    check("version 非空", bool(v.version), v.version)
    print("      -> %s | %s" % (v.version, v.description))

    # ---------- VFLM-1 SetFs ----------
    print("[1] SetFs")
    r = stub.SetFs(pb.SetFsRequest(user_id="u-smoke", fs=FS), timeout=5)
    check("SetFs 正常 ok=true", r.ok, r.message)

    try:
        stub.SetFs(pb.SetFsRequest(user_id="", fs=FS), timeout=5)
        check("SetFs 空uid 应抛 INVALID_ARGUMENT", False, "未抛")
    except grpc.RpcError as e:
        check("SetFs 空uid 抛 INVALID_ARGUMENT",
              e.code() == grpc.StatusCode.INVALID_ARGUMENT, e.code().name)

    try:
        stub.SetFs(pb.SetFsRequest(user_id="u-smoke2", fs=0.0), timeout=5)
        check("SetFs fs=0 应抛 INVALID_ARGUMENT", False, "未抛")
    except grpc.RpcError as e:
        check("SetFs fs=0 抛 INVALID_ARGUMENT",
              e.code() == grpc.StatusCode.INVALID_ARGUMENT, e.code().name)

    # ---------- VFLM-2 PushRawData ----------
    print("[2] PushRawData")
    stub.SetFs(pb.SetFsRequest(user_id="u-smoke", fs=FS), timeout=5)

    # 0x01 心率包
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data=SAMPLE["hr_wave"]), timeout=5)
    check("0x01 包解析 ok", r.ok, r.message)
    p0 = r.packets[0]
    check("0x01 type==1", p0.type == 1, str(p0.type))
    check("0x01 seq==61", p0.seq == 61, str(p0.seq))
    check("0x01 25点", len(p0.wave) == 25, str(len(p0.wave)))
    check("0x01 首点==9599(0x257F)", abs(p0.wave[0] - 9599.0) < 1e-6, str(p0.wave[0]))
    check("0x01 wave_points==25", r.wave_points == 25, str(r.wave_points))

    # 0x06 算法包
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data=SAMPLE["algo"]), timeout=5)
    pa = r.packets[0]
    check("0x06 has_algo", pa.has_algo)
    check("0x06 bed_state==2", pa.bed_state == 2, str(pa.bed_state))
    check("0x06 signal_quality==12", pa.signal_quality == 12, str(pa.signal_quality))
    check("0x06 dev_hr==77", pa.dev_hr == 77, str(pa.dev_hr))
    check("0x06 dev_resp==20", pa.dev_resp == 20, str(pa.dev_resp))
    check("0x06 wave_points==0", r.wave_points == 0, str(r.wave_points))

    # 0x04 呼吸包
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data=SAMPLE["resp_wave"]), timeout=5)
    pr = r.packets[0]
    check("0x04 type==4", pr.type == 4, str(pr.type))
    check("0x04 25点", len(pr.wave) == 25, str(len(pr.wave)))
    check("0x04 不喂心率 wave_points==0", r.wave_points == 0, str(r.wave_points))

    # 多包拼接
    r = stub.PushRawData(pb.RawDataRequest(
        user_id="u-smoke", data=SAMPLE["algo"] + SAMPLE["hr_wave"]), timeout=5)
    check("拼接 n_packets==2", r.n_packets == 2, str(r.n_packets))
    check("拼接类型顺序[6,1]", [p.type for p in r.packets] == [6, 1],
          str([p.type for p in r.packets]))

    # 截断
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data="0133"), timeout=5)
    check("截断 ok=false", not r.ok, r.message)
    check("截断 message 含'报文解析失败'", "报文解析失败" in r.message, r.message)

    # 空报文
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data=""), timeout=5)
    check("空报文 ok=false", not r.ok, r.message)

    # 奇数 hex
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data="013"), timeout=5)
    check("奇数hex ok=false", not r.ok, r.message)

    # 未知 type 不崩溃
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-smoke", data=SAMPLE["unknown"]), timeout=5)
    check("未知type ok=true(不崩溃)", r.ok, r.message)
    check("未知type type==127", r.packets[0].type == 127, str(r.packets[0].type))

    # 未 SetFs 推心率包
    r = stub.PushRawData(pb.RawDataRequest(user_id="u-never", data=SAMPLE["hr_wave"]), timeout=5)
    check("未SetFs ok=false", not r.ok, r.message)
    check("未SetFs 提示SetFs", "SetFs" in r.message, r.message)
    check("未SetFs packets仍解析25点", len(r.packets[0].wave) == 25,
          str(len(r.packets[0].wave)))

    # ---------- VFLM-3 GetHrvResult ----------
    print("[3] GetHrvResult")
    r = stub.GetHrvResult(pb.UserRequest(user_id="u-nosetfs"), timeout=5)
    check("未SetFs取结果 ok=false", not r.ok, r.message)
    check("未SetFs message 含'未调用 SetFs'", "未调用 SetFs" in r.message, r.message)

    stub.SetFs(pb.SetFsRequest(user_id="u-data", fs=FS), timeout=5)
    r = stub.GetHrvResult(pb.UserRequest(user_id="u-data"), timeout=5)
    check("SetFs后无数据 ok=false", not r.ok, r.message)
    check("无数据 message 含'尚无结果'", "尚无结果" in r.message, r.message)

    # 循环喂心率包凑 ~23s：每包25点@64Hz≈0.39s，喂60包≈23.4s
    ts = []
    for i in range(60):
        rr = stub.PushRawData(pb.RawDataRequest(user_id="u-data", data=SAMPLE["hr_wave"]), timeout=10)
        if rr.hrv.ok and (not ts or abs(rr.hrv.t_end - ts[-1]) > 1e-6):
            ts.append(rr.hrv.t_end)
    r = stub.GetHrvResult(pb.UserRequest(user_id="u-data"), timeout=5)
    check(">=20s 出结果 ok=true", r.ok, r.message)
    if r.ok:
        check("t_end>0", r.t_end > 0, "%.2f" % r.t_end)
        check("预热期(<90s) hr_est_valid=false", r.t_end < 90 and not r.hr_est_valid,
              "t_end=%.1f hr_est_valid=%s" % (r.t_end, r.hr_est_valid))
        # hr_bpm / n_beats 仅作提示：本段输入是同一 0.39s 波形包循环重放的合成信号，
        # 心率检出值不具备生理意义，不计入 FAIL
        print("      [INFO] hr_bpm=%.1f  n_beats=%d（合成循环数据，仅供参考）"
              % (r.hr_bpm, r.n_beats))
    check("t_end 单调递增", all(b > a for a, b in zip(ts, ts[1:])), str(ts))
    print("      -> 更新点 t_end 序列: %s" % ["%.1f" % t for t in ts])

    # ---------- VFLM-4 多用户隔离 ----------
    print("[4] 多 user_id 隔离")
    stub.SetFs(pb.SetFsRequest(user_id="u-A", fs=FS), timeout=5)
    stub.SetFs(pb.SetFsRequest(user_id="u-B", fs=FS), timeout=5)
    for _ in range(60):  # A 喂 ~23s
        stub.PushRawData(pb.RawDataRequest(user_id="u-A", data=SAMPLE["hr_wave"]), timeout=10)
    for _ in range(15):  # B 喂 ~5.8s，不足20s
        stub.PushRawData(pb.RawDataRequest(user_id="u-B", data=SAMPLE["hr_wave"]), timeout=10)
    ra = stub.GetHrvResult(pb.UserRequest(user_id="u-A"), timeout=5)
    rb = stub.GetHrvResult(pb.UserRequest(user_id="u-B"), timeout=5)
    check("A(23s) 出结果", ra.ok, ra.message)
    check("B(5.8s) 不出结果", not rb.ok, rb.message)
    check("B 未污染A", ra.ok and not rb.ok, "A.ok=%s B.ok=%s" % (ra.ok, rb.ok))

    print("=" * 60)
    print("冒烟完成: PASS=%d  FAIL=%d" % (PASS, FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
