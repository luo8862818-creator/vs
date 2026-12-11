# -*- coding: utf-8 -*-
"""根 conftest：YAML 数据驱动用例运行器（对标 pytest-sanmu-yaml 架构）。

架构（对标《智能服装后台算法测试项目使用说明书》）：
- pytest_collect_file   收集 tests/**/test_*.yaml，每个 YAML 文档 = 一条用例
- YamlItem.runtest      逐条执行 steps，按步骤关键字分发到业务层 / 断言层
- ctx                   {"result": 单值, "results": [多值], "vars": {...}} 用例内缓存
- ensure_server         服务未启动时自动拉起 bcg_alg_release/server.py（atexit 回收）
- Allure 作图           用例结束自动把 HR/HRV 时间序列图 attach 进报告（有 updates 时）

步骤词汇表
----------
业务动作（写入 ctx["result"] 并追加 ctx["results"]）：
  set_fs:            {user_id, fs?}                    -> bool
  set_fs_invalid:    {user_id?, fs?}                   期望抛 INVALID_ARGUMENT
  push_raw:          {user_id, data?|sample?|concat?|algo_bp?}  -> RawDataData
                     sample ∈ hr_wave/resp_wave/algo/unknown/accel；
                     concat 为 sample 列表拼接；
                     algo_bp: {sbp?, dbp?, hr?, resp?, bed_state?, quality?} 动态拼 0x06 包
  feed_hr_wave:      {user_id, target_seconds?}        -> [t_end, ...]
  get_hrv:           {user_id}                         -> HrvData
  get_version:       {}                                -> VersionData（V1.0.1）
  set_metrics:       {user_id, hr, resp, state}        -> bool
  set_metrics_invalid:{user_id?, hr?, resp?, state?}   期望抛 INVALID_ARGUMENT
  get_respiration:   {user_id}                         -> IntReplyData
  get_state:         {user_id}                         -> IntReplyData
  get_hypertension:  {user_id}                         -> IntReplyData（V1.0.1）
  set_params:        {**kwargs}                        -> bool，kwargs 对齐 ParamsRequest 字段
  set_params_invalid:{**kwargs}                         期望抛 INVALID_ARGUMENT
  get_params:        {}                                -> ParamsData（V1.0.1）
  load_ecg:          {path?|default?}                  -> ctx["vars"]["hexes"]
  load_vitals:       {path?|default?}                  -> ctx["vars"]["vitals"]
  extract_hr_wave:   {}                                -> ctx["vars"]["wave"]
  run_segment:       {fs?}                             -> HrvData（用 vars.wave）
  run_segment_invalid:{fs?}                            期望抛 INVALID_ARGUMENT
  run_push_wave:      {user_id, chunk_s?}               -> HrvData，vars["updates"]=[HrvData]
  run_push_raw_data: {user_id, loops?}                 -> HrvData，vars["updates"]=[(loop,HrvData)]

断言动作（读 ctx["result"] / results / vars，失败抛 AssertionError）：
  assert_ok:            true|false                     result.ok
  assert_value:         {op, value}                    result 本身（op: eq/ne/ge/gt/le/lt/contains/len_eq）
  assert_field:         {field, op, value}             result.<field>（支持 a.b / packets.0.type / hr_eff / h5m_*）
  assert_range:         {field, min, max}              min <= result.<field> <= max
  assert_hr_packet:     {index?}                       result.packets[index] 心率包字段
  assert_algo_packet:   {index?}                       result.packets[index] 算法包字段
  assert_monotonic:     true                           t_end 序列单调递增（feed 结果或 updates）
  assert_preheat:       true                           t_end<90 且 hr_est_valid=false
  assert_updates:       {min}                          vars["updates"] 数量下限
  assert_ecg_hexes:     {min_total?, has_hr?, has_algo?}
  assert_vitals:        {min_n?, hr_min?, hr_max?, mean_hr_min?, mean_hr_max?}
  assert_wave:          {min_points?, min_seconds?}
  assert_cross_validate: {max_bias}                    |BCG HR - vitals 均值 HR| <= max_bias
  assert_dual_window:   {five_min_after?}              双窗无异常：ok=true；t_end>=阈值(默认300s)时 has_5m=true
  assert_version:       {expected?}                   VersionData：version 匹配、build_time ISO、description 含「双窗」
  assert_params:        {defaults?: true, field?, op?, value?}  ParamsData：defaults=true 校出厂默认；否则单字段比对
  assert_int_reply:    {value?}                       IntReplyData：ok=true，可选比对 value

新增用例零代码：在 tests/test_business/*.yaml 用 `---` 追加 name + steps 即可。
"""
import copy
import functools
import os
import subprocess
import sys

import grpc
import pytest
import yaml

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.api.bcg_grpc_api import get_bcg_api          # noqa: E402
from core.business.bcg_biz import BcgBusiness          # noqa: E402
from core.utils.bcg_util import (                      # noqa: E402
    BcgAssert,
    DEVICE_BCG_FS_DEFAULT,
    PARAM_DEFAULTS,
    SAMPLE_ACCEL,
    SAMPLE_ALGO,
    SAMPLE_HR_WAVE,
    SAMPLE_RESP_WAVE,
    SAMPLE_UNKNOWN,
    algo_hex,
    extract_hr_wave_from_hexes,
    load_ecg_file,
    load_vitals_file,
    vitals_summary,
)

# ---- 服务地址 / 自动拉起（YAML 用例的唯一服务入口） ----
ADDR = os.environ.get("BCG_ADDR", "127.0.0.1:50051")
# 被测版本：releases/vX.Y.Z，可用环境变量 BCG_RELEASE_DIR 覆盖
RELEASE_DIR = os.environ.get(
    "BCG_RELEASE_DIR",
    os.path.join(_ROOT, "releases", "v1.0.1"))
SERVER_PY = os.path.join(RELEASE_DIR, "server.py")
AUTO_START = os.environ.get("BCG_AUTO_START", "1") != "0"

# ---- 默认真实数据路径（同 tests/test_bcg/test_bcg_real_data.py） ----
DEFAULT_ECG = os.path.join(
    _ROOT, "datas", "20260921", "20260921床垫",
    "2026-09-21 付高宇-仰卧-床垫-ecg.txt")
DEFAULT_VITALS = os.path.join(
    _ROOT, "datas", "20260921", "20260921血氧仪",
    "付高宇_仰卧_20260921_162834_vitals.txt")

_SAMPLE_MAP = {
    "hr_wave": SAMPLE_HR_WAVE,
    "resp_wave": SAMPLE_RESP_WAVE,
    "algo": SAMPLE_ALGO,
    "unknown": SAMPLE_UNKNOWN,
    "accel": SAMPLE_ACCEL,
}

# ==========================================================================
# Session 级缓存基础设施 —— 同一份 ecg.txt 被 MSTM-22/23/24/25 四条用例
# 独立重复 PushRawData，浪费 ~75% 时间；以下缓存让 90 份数据各跑一次即可。
# ==========================================================================

@functools.lru_cache(maxsize=None)
def _load_ecg_cached(abs_path: str):
    """ecg.txt 只读解析一次，后续直接命中（90 份 → 90 次，不是 360 次）。"""
    return tuple(load_ecg_file(abs_path))


@functools.lru_cache(maxsize=None)
def _load_vitals_cached(abs_path: str):
    """vitals.txt 只读解析一次。"""
    return load_vitals_file(abs_path)


@functools.lru_cache(maxsize=None)
def _extract_wave_cached(hexes_tuple: tuple):
    """hexes → wave 也缓存；输入是 tuple 才能 hash。"""
    return extract_hr_wave_from_hexes(list(hexes_tuple))


# run_push_raw_data 缓存：key = (abs_ecg_path, loops)，value = (final, updates)
# 注意：故意不把 user_id 放进 key —— 算法对同一份 ecg 的输出是确定性的，
# user_id 只是服务端会话标签，不影响 HrvData 的数值结果。
_RAW_DATA_CACHE = {}


def _attach_result_plot(ctx, case_name):
    """用例结束自动作图并 attach 到 Allure（真实数据通路有 vars["updates"] 时）。

    图 1：HR 时间序列（hr_bpm / hr_est_bpm 有效段，有 vitals 时叠加 CMS50E 均值线）
    图 2：HRV 时间序列（sdnn_ms / rmssd_ms）
    作图失败仅打印警告，不影响测试结果。
    """
    updates = ctx["vars"].get("updates")
    if not updates:
        return
    try:
        import allure
        import io as _io
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import pyplot as plt
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False

        items = [u[1] if isinstance(u, tuple) else u for u in updates]
        t = [u.t_end for u in items]
        hr = [u.hr_bpm for u in items]
        hr_est = [u.hr_est_bpm if u.hr_est_valid else None for u in items]
        sdnn = [u.sdnn_ms for u in items]
        rmssd = [u.rmssd_ms for u in items]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
        ax1.plot(t, hr, ".-", ms=3, lw=0.8, label="hr_bpm (RR)")
        xs = [a for a, b in zip(t, hr_est) if b is not None]
        ys = [b for b in hr_est if b is not None]
        if xs:
            ax1.plot(xs, ys, ".-", ms=3, lw=0.8, label="hr_est_bpm (est)")
        vit = ctx["vars"].get("vitals")
        if vit and vit[0]:
            mean_hr = sum(vit[0]) / len(vit[0])
            ax1.axhline(mean_hr, color="r", ls="--", lw=1,
                        label="CMS50E mean %.1f" % mean_hr)
        ax1.set_ylabel("HR (bpm)")
        ax1.set_ylim(0, 200)
        ax1.legend(loc="best", fontsize=8)
        ax1.grid(alpha=0.3)
        ax1.set_title(case_name, fontsize=10)

        ax2.plot(t, sdnn, ".-", ms=3, lw=0.8, label="sdnn_ms")
        ax2.plot(t, rmssd, ".-", ms=3, lw=0.8, label="rmssd_ms")
        ax2.set_xlabel("t_end (s)")
        ax2.set_ylabel("HRV (ms)")
        ax2.legend(loc="best", fontsize=8)
        ax2.grid(alpha=0.3)

        buf = _io.BytesIO()
        fig.tight_layout()
        fig.savefig(buf, format="png", dpi=110)
        plt.close(fig)
        allure.attach(buf.getvalue(), name="结果趋势图",
                      attachment_type=allure.attachment_type.PNG)
    except Exception as e:  # noqa: BLE001
        print("\n[WARN] Allure 作图失败（不影响结果）：%s" % e)

# ---- 业务 / 断言单例（懒加载，对标 manual 的 vs_api 门面） ----
_BIZ = None
_ASSERT = None
_SERVER_PROC = None           # subprocess.Popen，仅当本进程拉起时才非 None
_WE_STARTED_SERVER = False    # 标记服务是否由本进程启动（atexit 回收的前提）


def _server_ready(addr: str, timeout: float) -> bool:
    """探测服务端口是否就绪。用完 channel 立即 close，避免 fd 泄漏。"""
    ch = grpc.insecure_channel(addr)
    try:
        grpc.channel_ready_future(ch).result(timeout=timeout)
        return True
    except grpc.FutureTimeoutError:
        return False
    finally:
        try:
            ch.close()
        except Exception:
            pass


def _stop_server():
    """仅当本进程拉起过服务时才 terminate，避免误杀外部/并发进程。"""
    global _SERVER_PROC, _WE_STARTED_SERVER
    if not _WE_STARTED_SERVER or _SERVER_PROC is None:
        return
    _SERVER_PROC.terminate()
    try:
        _SERVER_PROC.wait(timeout=5)
    except subprocess.TimeoutExpired:
        _SERVER_PROC.kill()
    _SERVER_PROC = None
    _WE_STARTED_SERVER = False


def ensure_server():
    """确保 BCG 服务可用：已启动则复用，否则拉起 bcg_alg_release/server.py。

    自定义 YamlItem 不触发 pytest fixture（autouse 也不生效），
    故 YAML 通路在首个业务动作处懒拉起；仅本进程拉起的服务才 atexit 回收。
    """
    global _SERVER_PROC, _WE_STARTED_SERVER
    if _server_ready(ADDR, timeout=1.0):
        _WE_STARTED_SERVER = False   # 服务原本就在，别去碰它
        return
    if not AUTO_START:
        raise RuntimeError(
            "BCG 服务 %s 未监听，且 BCG_AUTO_START=0 禁止自动拉起" % ADDR)
    import atexit
    # DEVNULL 避免高日志量挂起进程；启动失败时会读 PIPE 取错误（见下分支）
    _SERVER_PROC = subprocess.Popen(
        [sys.executable, SERVER_PY, "--addr", ADDR],
        cwd=RELEASE_DIR,
    )
    if not _server_ready(ADDR, timeout=30):
        proc, _SERVER_PROC = _SERVER_PROC, None
        proc.terminate()
        raise RuntimeError("BCG 服务自动启动失败：未在 30s 内监听 %s" % ADDR)
    _WE_STARTED_SERVER = True
    atexit.register(_stop_server)


def _biz() -> BcgBusiness:
    global _BIZ
    if _BIZ is None:
        ensure_server()
        _BIZ = BcgBusiness(get_bcg_api(addr=ADDR))
    return _BIZ


def _assert() -> BcgAssert:
    global _ASSERT
    if _ASSERT is None:
        _ASSERT = BcgAssert()
    return _ASSERT


# ==========================================================================
# 步骤分发适配器（manual 的 pytest_yaml_run_step 等价物）
# ==========================================================================

_OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "ge": lambda a, b: a >= b,
    "gt": lambda a, b: a > b,
    "le": lambda a, b: a <= b,
    "lt": lambda a, b: a < b,
    "contains": lambda a, b: b in a,
    "len_eq": lambda a, b: len(a) == b,
}


def _get_field(obj, path):
    """支持点号路径：a.b / packets.0.type；hr_eff = est 有效取 est 否则 RR 口径。"""
    if path == "hr_eff" and hasattr(obj, "hr_est_valid"):
        return obj.hr_est_bpm if obj.hr_est_valid and obj.hr_est_bpm > 0 else obj.hr_bpm
    for part in path.split("."):
        if isinstance(obj, (list, tuple)) and part.isdigit():
            obj = obj[int(part)]
        else:
            obj = getattr(obj, part)
    return obj


def _check(op, actual, expected, what):
    fn = _OPS.get(op)
    assert fn is not None, "%s：未知 op %r（支持 %s）" % (what, op, sorted(_OPS))
    assert fn(actual, expected), \
        "%s：期望 %s %r，实际 %r" % (what, op, expected, actual)


def _resolve_path(p):
    """path 缺省用 default 标记；相对路径基于项目根解析。"""
    path = p.get("path")
    if not path:
        return None
    return path if os.path.isabs(path) else os.path.join(_ROOT, path)


def _resolve_raw_data(p):
    if "data" in p:
        return p["data"]
    if "sample" in p:
        return _SAMPLE_MAP[p["sample"]]
    if "algo_bp" in p:
        return algo_hex(**p["algo_bp"])
    if "concat" in p:
        return "".join(_SAMPLE_MAP[k] for k in p["concat"])
    raise ValueError("push_raw 步骤需要 data / sample / concat / algo_bp 之一")


def _updates_t_seq(ctx):
    """vars['updates'] 统一成 t_end 序列（兼容 [(loop,HrvData)] 与 [HrvData]）。"""
    seq = []
    for u in ctx["vars"].get("updates", []):
        hrv = u[1] if isinstance(u, tuple) else u
        seq.append(hrv.t_end)
    return seq


def _store(ctx, result):
    ctx["result"] = result
    if result is not None:
        ctx["results"].append(result)


def run_step(step: dict, ctx: dict):
    """单个 YAML 步骤 → 业务调用 / 断言。对标 manual conftest 的 if "动作" in step 分支。"""
    if not isinstance(step, dict) or len(step) != 1:
        raise ValueError("非法步骤（应为单键字典）：%r" % (step,))
    biz, ba = _biz(), _assert()
    key, p = next(iter(step.items()))
    p = p if p is not None else {}

    # ---------------- 业务动作 ----------------
    if key == "set_fs":
        _store(ctx, biz.set_fs(p["user_id"], p.get("fs")))
    elif key == "set_fs_invalid":
        biz.expect_invalid_arg(
            lambda: biz.api.set_fs(p.get("user_id", ""), p.get("fs", 0.0)),
            "SetFs(%s)" % p)
        _store(ctx, True)
    elif key == "push_raw":
        _store(ctx, biz.push_raw(p.get("user_id", ""), _resolve_raw_data(p)))
    elif key == "push_raw_invalid":
        biz.expect_invalid_arg(
            lambda: biz.api.push_raw_data(p.get("user_id", ""),
                                          p.get("data", SAMPLE_HR_WAVE)),
            "PushRawData(%s)" % p)
        _store(ctx, True)
    elif key == "feed_hr_wave":
        _store(ctx, biz.feed_hr_wave(p["user_id"],
                                      target_seconds=p.get("target_seconds", 25.0)))
    elif key == "get_hrv":
        _store(ctx, biz.get_hrv(p["user_id"]))
    elif key == "load_ecg":
        path = DEFAULT_ECG if p.get("default", True) and not p.get("path") \
            else _resolve_path(p)
        ctx["vars"]["ecg_path"] = path   # 记住绝对路径，run_push_raw_data 缓存用
        ctx["vars"]["hexes"] = list(_load_ecg_cached(path))  # 缓存命中时秒出
        _store(ctx, len(ctx["vars"]["hexes"]))
    elif key == "load_vitals":
        path = DEFAULT_VITALS if p.get("default", True) and not p.get("path") \
            else _resolve_path(p)
        ctx["vars"]["vitals"] = _load_vitals_cached(path)
        _store(ctx, len(ctx["vars"]["vitals"][0]))
    elif key == "extract_hr_wave":
        ctx["vars"]["wave"] = _extract_wave_cached(tuple(ctx["vars"]["hexes"]))
        _store(ctx, int(ctx["vars"]["wave"].size))
    elif key == "run_segment":
        _store(ctx, biz.run_segment(ctx["vars"]["wave"],
                                    fs=p.get("fs", DEVICE_BCG_FS_DEFAULT)))
    elif key == "run_segment_invalid":
        # BUG-005：AnalyzeSegment(fs=0.001) 应抛 INVALID_ARGUMENT
        biz.expect_invalid_arg(
            lambda: biz.api.analyze_segment(
                ctx["vars"].get("wave", [1.0] * 100),
                fs=p.get("fs", 0.001)),
            "AnalyzeSegment(fs=%s)" % p.get("fs", 0.001))
        _store(ctx, True)
    elif key == "run_segment_nan":
        # 健壮性：构造含 NaN/inf 的波形喂 AnalyzeSegment，服务不应崩溃
        import math
        bad = [1.0, 2.0, float("nan"), 4.0, float("inf"), -float("inf"), 7.0]
        # 拼一段正常波形 + NaN 段，避免 core 直接空数组报错
        wave = [float(i) for i in range(500)] + bad * 50 + [float(i) for i in range(500)]
        try:
            rep = biz.api.analyze_segment(wave, fs=DEVICE_BCG_FS_DEFAULT)
            _store(ctx, rep)
        except Exception as e:
            _store(ctx, type("R", (), {"ok": False, "message": "exception: %s" % e,
                                       "n_beats": 0, "hr_bpm": 0.0, "sdnn": 0.0})())
    elif key == "run_push_wave":
        final, updates = biz.run_push_wave(
            ctx["vars"]["wave"], fs=p.get("fs", DEVICE_BCG_FS_DEFAULT),
            user_id=p["user_id"], chunk_s=p.get("chunk_s", 2.0))
        ctx["vars"]["updates"] = updates
        _store(ctx, final)
    elif key == "run_push_raw_data":
        # 大头优化：同一份 ecg.txt 只跑一次 gRPC PushRawData 链
        loops = p.get("loops", 1)
        ecg_path = ctx["vars"].get("ecg_path")
        cache_key = (ecg_path, loops) if ecg_path else None

        if cache_key and cache_key in _RAW_DATA_CACHE:
            # 缓存命中 —— 深拷贝避免多个用例共享同一个 HrvData 对象
            final, updates = copy.deepcopy(_RAW_DATA_CACHE[cache_key])
        else:
            final, updates = biz.run_push_raw_data(
                ctx["vars"]["hexes"], user_id=p["user_id"], loops=loops)
            if cache_key:
                _RAW_DATA_CACHE[cache_key] = (final, updates)

        ctx["vars"]["updates"] = updates
        _store(ctx, final)

    # ---- V1.0.1 新增业务动作 ----
    elif key == "get_version":
        _store(ctx, biz.get_version())
    elif key == "set_metrics":
        _store(ctx, biz.set_metrics(p["user_id"], p["hr"], p["resp"], p["state"]))
    elif key == "set_metrics_invalid":
        # BUG-008：SetMetrics 负数 hr/resp/state 应抛 INVALID_ARGUMENT
        biz.expect_invalid_arg(
            lambda: biz.api.set_metrics(p.get("user_id", "x"),
                                        p.get("hr", -1),
                                        p.get("resp", -1),
                                        p.get("state", -1)),
            "SetMetrics(%s)" % p)
        _store(ctx, True)
    elif key == "get_respiration":
        _store(ctx, biz.get_respiration(p["user_id"]))
    elif key == "get_state":
        _store(ctx, biz.get_state(p["user_id"]))
    elif key == "get_hypertension":
        _store(ctx, biz.get_hypertension(p["user_id"]))
    elif key == "set_params":
        _store(ctx, biz.set_params(**p))
    elif key == "set_params_invalid":
        biz.expect_invalid_arg(lambda: biz.api.set_params(**p),
                               "SetParams(%s)" % p)
        _store(ctx, True)
    elif key == "get_params":
        _store(ctx, biz.get_params())

    # ---------------- 断言动作 ----------------
    elif key == "assert_ok":
        expected = bool(p)
        actual = bool(getattr(ctx["result"], "ok", None))
        assert actual == expected, "assert_ok：期望 ok=%s，实际 %s（message=%s）" % (
            expected, actual, getattr(ctx["result"], "message", ""))
    elif key == "assert_value":
        _check(p["op"], ctx["result"], p["value"], "assert_value")
    elif key == "assert_field":
        _check(p["op"], _get_field(ctx["result"], p["field"]), p["value"],
               "assert_field(%s)" % p["field"])
    elif key == "assert_range":
        v = _get_field(ctx["result"], p["field"])
        assert p["min"] <= v <= p["max"], \
            "assert_range(%s)：期望 [%s, %s]，实际 %r" % (p["field"], p["min"], p["max"], v)
    elif key == "assert_hr_packet":
        ba.assert_hr_wave_packet(ctx["result"].packets[p.get("index", 0)])
    elif key == "assert_algo_packet":
        ba.assert_algo_packet(ctx["result"].packets[p.get("index", 0)])
    elif key == "assert_monotonic":
        seq = ctx["result"] if isinstance(ctx["result"], list) else _updates_t_seq(ctx)
        ba.assert_monotonic_t_end([float(t) for t in seq])
    elif key == "assert_preheat":
        r = ctx["result"]
        assert r.t_end < 90, "assert_preheat：t_end=%.1f 已超 90s 预热期" % r.t_end
        assert not r.hr_est_valid, "assert_preheat：t_end=%.1f(<90s) hr_est_valid 应为 false" % r.t_end
    elif key == "assert_updates":
        n = len(ctx["vars"].get("updates", []))
        assert n >= p["min"], "assert_updates：更新点 %d < %d" % (n, p["min"])
    elif key == "assert_ecg_hexes":
        hexes = ctx["vars"]["hexes"]
        if "min_total" in p:
            assert len(hexes) >= p["min_total"], \
                "ecg 解析条数 %d < %d" % (len(hexes), p["min_total"])
        if p.get("has_hr"):
            assert any(h.startswith("01") for h in hexes), "未发现 0x01 心率包"
        if p.get("has_algo"):
            assert any(h.startswith("06") for h in hexes), "未发现 0x06 算法包"
    elif key == "assert_vitals":
        hrs, _ = ctx["vars"]["vitals"]
        if "min_n" in p:
            assert len(hrs) >= p["min_n"], "vitals 条数 %d < %d" % (len(hrs), p["min_n"])
        lo, hi = p.get("hr_min"), p.get("hr_max")
        if lo is not None and hi is not None:
            bad = [h for h in hrs if not lo <= h <= hi]
            assert not bad, "vitals HR 越界 [%s,%s]：%s" % (lo, hi, bad[:5])
        mlo, mhi = p.get("mean_hr_min"), p.get("mean_hr_max")
        if mlo is not None and mhi is not None:
            mean_hr = vitals_summary(hrs, ctx["vars"]["vitals"][1])["mean_hr"]
            assert mlo <= mean_hr <= mhi, "mean_hr=%.1f 不在 [%s,%s]" % (mean_hr, mlo, mhi)
    elif key == "assert_wave":
        wave = ctx["vars"]["wave"]
        if "min_points" in p:
            assert wave.size >= p["min_points"], "波形点数 %d < %d" % (wave.size, p["min_points"])
        if "min_seconds" in p:
            sec = wave.size / DEVICE_BCG_FS_DEFAULT
            assert sec >= p["min_seconds"], "波形时长 %.1fs < %ss" % (sec, p["min_seconds"])
    elif key == "assert_cross_validate":
        hrs, spo2s = ctx["vars"]["vitals"]
        ref = vitals_summary(hrs, spo2s)
        assert ref is not None and ref["n"] > 0, "vitals 为空，无法交叉验证"
        hr_bcg = _get_field(ctx["result"], "hr_eff")
        bias = hr_bcg - ref["mean_hr"]
        print("\nBCG HR=%.1f | CMS50E 均值 HR=%.1f | 偏差=%+.1f bpm"
              % (hr_bcg, ref["mean_hr"], bias))
        assert abs(bias) <= p["max_bias"], \
            "BCG HR %.1f 与 CMS50E %.1f 偏差 %+.1f 超出 ±%s bpm" % (
                hr_bcg, ref["mean_hr"], bias, p["max_bias"])
    elif key == "assert_dual_window":
        r = ctx["result"]
        assert r.ok, "双窗方案运行异常：%s" % r.message
        threshold = p.get("five_min_after", 300.0)
        if r.t_end >= threshold:
            assert r.has_5m, \
                "t_end=%.1f >= %.0f 但 5 分钟结算窗 hrv_5m 未出" % (r.t_end, threshold)
            print("\n双窗验证：t_end=%.1f >= %.0f，hrv_5m 已出" % (r.t_end, threshold))
        else:
            print("\n双窗验证：t_end=%.1f < %.0f，实时窗正常无异常（数据不足 5 分钟窗）"
                  % (r.t_end, threshold))
    elif key == "assert_version":
        ba.assert_version(ctx["result"], expected_version=p.get("expected", "V1.0.1"))
    elif key == "assert_params":
        if p.get("defaults"):
            ba.assert_params_default(ctx["result"])
        else:
            _check(p["op"], _get_field(ctx["result"], p["field"]), p["value"],
                   "assert_params(%s)" % p["field"])
    elif key == "assert_int_reply":
        ba.assert_int_reply(ctx["result"], expected_value=p.get("value"))
    else:
        raise ValueError("未知步骤关键字：%r（详见根 conftest.py 词汇表）" % key)


# ==========================================================================
# YAML 用例收集器（对标 pytest-sanmu-yaml：test_*.yaml -> 每文档一条用例）
# ==========================================================================

def pytest_collect_file(parent, file_path):
    if file_path.suffix in (".yaml", ".yml") and file_path.name.startswith("test_"):
        return YamlFile.from_parent(parent, path=file_path)
    return None


class YamlFile(pytest.File):
    def collect(self):
        with open(str(self.path), encoding="utf-8") as f:
            docs = [d for d in yaml.safe_load_all(f) if d]
        # 兼容两种写法：--- 分隔的多文档（每文档一条用例）或单文档顶层列表
        cases = []
        for doc in docs:
            cases.extend(doc if isinstance(doc, list) else [doc])
        for i, case in enumerate(cases):
            if not isinstance(case, dict) or "name" not in case:
                raise ValueError("%s 第 %d 条用例缺 name 字段" % (self.path, i + 1))
            yield YamlItem.from_parent(self, name=str(case["name"]), case=case)


class YamlItem(pytest.Item):
    def __init__(self, *, case, **kwargs):
        super().__init__(**kwargs)
        self.case = case

    def runtest(self):
        ctx = {"result": None, "results": [], "vars": {}}
        # 每条 YAML 用例跑之前手动重置全局算法参数，防止参数类用例跨用例污染
        # （自定义 YamlItem 不走 pytest fixture 机制，autouse fixture 无效）
        try:
            ensure_server()
            _biz().api.set_params(**PARAM_DEFAULTS)
        except Exception:
            pass
        try:
            for step in self.case.get("steps", []):
                run_step(step, ctx)
        finally:
            _attach_result_plot(ctx, self.name)

    def repr_failure(self, excinfo):
        return "YAML 用例失败 [%s]\n%s" % (self.name, excinfo.value)

    def reportinfo(self):
        return self.path, 0, "yaml: %s" % self.name
