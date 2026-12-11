# -*- coding: utf-8 -*-
"""根 conftest：YAML 数据驱动用例运行器（业务方法风格，对标 backend_clothes/conftest.py）。

架构
----
- pytest_collect_file   收集 tests/**/test_*.yaml，每个文档 = 一条用例
- runtest              逐条执行 steps，按步骤关键字分发到 core.business.biz.use_<域>
- ctx                  {"result": 单值, "results": [多值], "vars": {...}} 用例内缓存
- ensure_server         服务未启动时自动拉起 releases/v1.2.37/python/server.py（atexit 回收）

步骤关键字即业务方法名；文件级业务（get_sleep_for_clothes/get_sleep_for_mattress）
内部已固化「读文件→init→喂→get→clear→model 封装」，yaml 用例只写「跑哪个文件+断言」。

业务动作（写入 ctx["result"]，有返回列表语义的同时 append ctx["results"]）
----------------------------------------------------------------
版本/框架:
  get_version:           {}                          -> (code, version_str)
实时业务(AGLW-2):
  init_alg:              {username}
  add_data:              {username, ts, temp?, humi?, status?, steps?, intensity?, realtime_intensity?}
  get_metric:            {username, getter}           getter: get_calories/get_steps/get_status/get_humi/get_temp/get_intensity/get_realtime_intensity/get_fatigue/get_pressure
  get_metric_by_ts:      {username, getter, ts}
  add_history_data:      {username, ts, temp?, ...}
  clear_data:            {username, ts?}
  clear_history_data:    {username, ts?}
  get_clothes_num:       {username}
  delete_clothes:        {username, mac?}
  get_all_usernames:     {}
服装睡眠(AGLW-3):
  get_sleep_for_clothes: {username, file_path}        文件级完整流程，-> SleepInfoData
  get_sleep_for_sc01:    {username}
  feed_manual_stages:    {username, stages, base_ms}
  get_wake_up_event:     {username}
床垫睡眠(AGLW-4):
  get_sleep_for_mattress:{username, file_path}         文件级完整流程，-> SleepInfoData
  get_fused_sleep:       {username}
床垫生理(AGLW-5):
  mattress_add_data:     {username, ts, hr?, resp?, quality?, quiet?, move?}
  mattress_get:          {username, getter, ts?}       getter: get_heartrate/get_respiratory/...
  mattress_clear:        {username, ts?}
跌倒/趴睡(AGLW-6):
  fall_check:            {username}
  prone_check:           {username}
状态统计(AGLW-7):
  get_status_statistic:  {username, ts_s, ts_e}       -> StatusInfoListData
用户设置(AGLW-7):
  set_timezone:          {username, tz?}
  get_timezone:          {username}
  set_clothes_type:      {username, clothes_type}
  set_params:            {username, code, threshold, window}   成功=1/失败=0
  get_params:            {username, code}
  humi_to_comfort:       {humi}
  update_user_info:      {username, sex?, age?, height?, weight?, target_steps?}
  get_user_info:         {username}
兜底:
  call_rpc:              {method, **fields}            万能透传 api 方法

断言动作（读 ctx["result"]，失败抛 AssertionError）
--------------------------------------------------
  assert_value:          {op, value}                  result 本身（eq/ne/ge/gt/le/lt/contains/len_eq）
  assert_field:          {field, op, value}           result.<field>（支持 a.b / stages.0.stage）
  assert_range:          {field, min, max}
  assert_code:           {value}                      IntData.value == value
  assert_ok:            (无参)                        IntData.value == 0
  assert_not_negative:                                 IntData.value >= 0
  assert_version:        {expected?}
  assert_sleep_ok:       {min_stages?}                SleepInfoData ret==0 + 占比和≈1
  assert_sleep_no_data:                                无人负样本
  assert_status_sorted:
  assert_len:            {field?, value}
"""
import os
import subprocess
import sys
import time

import grpc
import pytest
import yaml

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.business import biz                              # noqa: E402
from core.api.config import (                             # noqa: E402
    ADDR as _CFG_ADDR, RELEASE_DIR as _CFG_RELEASE_DIR,
    SERVER_PY as _CFG_SERVER_PY,
    CLOTHES_NOMAL_DIR, CLOTHES_NOBODY_DIR, MATTRESS_DIR,
)
from core.api.enums import AlgErrorCode                    # noqa: E402
from core.utils.sleep_util import SleepAssert, list_clothes_nomal_files, list_clothes_nobody_files, list_mattress_files  # noqa: E402
from core.utils.status_statistic_util import StatusStatisticAssert  # noqa: E402

# ---- 服务地址 / 自动拉起 ----
ADDR = os.environ.get("CLOTHES_ADDR", _CFG_ADDR)
RELEASE_DIR = os.environ.get("CLOTHES_RELEASE_DIR", _CFG_RELEASE_DIR)
SERVER_PY = os.environ.get("CLOTHES_SERVER_PY", _CFG_SERVER_PY)
AUTO_START = os.environ.get("CLOTHES_AUTO_START", "1") != "0"
EXPECTED_VERSION = "1.2.37"


def _abs(p):
    return p if os.path.isabs(p) else os.path.join(_ROOT, p)


_SERVER_PROC = None
_WE_STARTED_SERVER = False
_SLEEP_ASSERT = SleepAssert()
_STATUS_ASSERT = StatusStatisticAssert()


def _server_ready(addr, timeout):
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
    global _SERVER_PROC, _WE_STARTED_SERVER
    if _server_ready(ADDR, timeout=1.0):
        _WE_STARTED_SERVER = False
        return
    if not AUTO_START:
        raise RuntimeError("服务 %s 未监听，且 CLOTHES_AUTO_START=0" % ADDR)
    import atexit
    host, port = ADDR.rsplit(":", 1)
    _SERVER_PROC = subprocess.Popen(
        [sys.executable, SERVER_PY, "--host", host, "--port", port, "--workers", "10"],
        cwd=os.path.join(RELEASE_DIR, "python"))
    if not _server_ready(ADDR, timeout=30):
        proc, _SERVER_PROC = _SERVER_PROC, None
        proc.terminate()
        raise RuntimeError("服务自动启动失败：未在 30s 内监听 %s" % ADDR)
    _WE_STARTED_SERVER = True
    atexit.register(_stop_server)


# ---- 步骤分发辅助 ----
_OPS = {
    "eq": lambda a, b: a == b, "ne": lambda a, b: a != b,
    "ge": lambda a, b: a >= b, "gt": lambda a, b: a > b,
    "le": lambda a, b: a <= b, "lt": lambda a, b: a < b,
    "contains": lambda a, b: b in a, "len_eq": lambda a, b: len(a) == b,
    "in": lambda a, b: a in b,
}


def _get_field(obj, path):
    for part in path.split("."):
        if isinstance(obj, (list, tuple)) and part.isdigit():
            obj = obj[int(part)]
        else:
            obj = getattr(obj, part)
    return obj


def _check(op, actual, expected, what):
    fn = _OPS.get(op)
    assert fn is not None, "%s：未知 op %r" % (what, op)
    assert fn(actual, expected), "%s：期望 %s %r，实际 %r" % (what, op, expected, actual)


def _resolve_ts(p, key, ctx):
    v = p.get(key)
    if v is None:
        return None
    if isinstance(v, str) and v.startswith("@"):
        off = int(v[1:]) if len(v) > 1 else 0
        return ctx["vars"]["base_ts"] + off
    return int(v)


def _store(ctx, result, append=False):
    ctx["result"] = result
    if append and result is not None:
        ctx["results"].append(result)


def _file_arg(p, ctx):
    """file_path 支持 datas: 前缀取默认数据，或相对/绝对路径。
    别名支持：
      datas:clothes_nomal       -> 第一个有效文件
      datas:clothes_nomal:last  -> 最后一个
      datas:clothes_nomal[3]    -> 第 4 个（按排序）
    """
    fp = p.get("file_path")
    if fp is None:
        return None

    def _pick(files, spec):
        """spec: '' / ':last' / '[3]'"""
        if spec.endswith(":last"):
            return files[-1]
        if spec.startswith("[") and spec.endswith("]"):
            idx = int(spec[1:-1])
            return files[idx]
        return files[0]

    if fp.startswith("datas:clothes_nomal"):
        base, spec = fp.split("datas:clothes_nomal", 1)
        files = [f for f in list_clothes_nomal_files()
                 if f.endswith(".txt") and "start_ts=0" not in os.path.basename(f)]
        if not files:
            files = [f for f in list_clothes_nomal_files() if f.endswith(".txt")]
        return _pick(files, spec)
    if fp.startswith("datas:clothes_nobody"):
        files = list_clothes_nobody_files()
        return _pick(files, fp.split("datas:clothes_nobody", 1)[1])
    if fp.startswith("datas:mattress_night"):
        from core.utils.sleep_util import list_mattress_night_files
        files = list_mattress_night_files()
        return _pick(files, fp.split("datas:mattress_night", 1)[1])
    if fp.startswith("datas:mattress_processed"):
        from core.utils.sleep_util import list_mattress_processed_files
        files = list_mattress_processed_files()
        return _pick(files, fp.split("datas:mattress_processed", 1)[1])
    if fp.startswith("datas:mattress"):
        files = list_mattress_files()
        return _pick(files, fp.split("datas:mattress", 1)[1])
    return fp if os.path.isabs(fp) else os.path.join(_ROOT, fp)


def run_step(step, ctx):
    if not isinstance(step, dict) or len(step) != 1:
        raise ValueError("非法步骤：%r" % (step,))
    key, p = next(iter(step.items()))
    p = p if p is not None else {}
    ts = _resolve_ts(p, "ts", ctx)

    # ---------------- 业务动作 ----------------
    if key == "get_version":
        _store(ctx, biz.use_settings.get_sleep_clothes_version())
    elif key == "init_alg":
        _store(ctx, biz.use_calorie.init_alg(p["username"]))
    elif key == "add_data":
        _store(ctx, biz.use_calorie.add_data(
            p["username"], ts, temp=p.get("temp", 36.5), humi=p.get("humi", 50),
            status=p.get("status", 0), steps=p.get("steps", 0),
            intensity=p.get("intensity", 0),
            realtime_intensity=p.get("realtime_intensity", 0)))
    elif key == "get_metric":
        _store(ctx, getattr(biz.use_calorie, p["getter"])(p["username"]))
    elif key == "get_metric_by_ts":
        _store(ctx, getattr(biz.use_calorie, p["getter"])(p["username"], ts))
    elif key == "add_history_data":
        _store(ctx, biz.use_calorie.add_history_data(
            p["username"], ts, temp=p.get("temp", 36.0), humi=p.get("humi", 55),
            status=p.get("status", 0), steps=p.get("steps", 0),
            intensity=p.get("intensity", 0),
            realtime_intensity=p.get("realtime_intensity", 0)))
    elif key == "clear_data":
        _store(ctx, biz.use_calorie.clear_data(p["username"], p.get("ts", -1)))
    elif key == "clear_history_data":
        _store(ctx, biz.use_calorie.clear_history_data(p["username"], p.get("ts", -1)))
    elif key == "get_clothes_num":
        _store(ctx, biz.use_calorie.get_clothes_num(p["username"]))
    elif key == "delete_clothes":
        _store(ctx, biz.use_calorie.delete_clothes(p["username"], p.get("mac")))
    elif key == "get_all_usernames":
        _store(ctx, biz.use_calorie.get_all_usernames())
    # ---- 服装睡眠 ----
    elif key == "get_sleep_for_clothes":
        _store(ctx, biz.use_sleep_clothes.get_sleep_for_clothes(
            p["username"], _file_arg(p, ctx)), append=True)
    elif key == "get_sleep_for_sc01":
        _store(ctx, biz.use_sleep_clothes.get_sleep_for_sc01(p["username"]))
    elif key == "feed_manual_stages":
        _store(ctx, biz.use_sleep_clothes.feed_manual_stages(
            p["username"], p["stages"], int(p["base_ms"])), append=True)
    elif key == "get_wake_up_event":
        _store(ctx, biz.use_sleep_clothes.get_wake_up_event(p["username"]))
    # ---- 床垫睡眠 ----
    elif key == "get_sleep_for_mattress":
        _store(ctx, biz.use_sleep_mattress.get_sleep_for_mattress(
            p["username"], _file_arg(p, ctx)), append=True)
    elif key == "get_fused_sleep":
        _store(ctx, biz.use_sleep_mattress.get_fused_sleep(p["username"]))
    elif key == "add_sleep_stage_sc01":
        _store(ctx, biz.use_sleep_clothes.add_sleep_stage_sc01(
            p["username"], ts, duration=p.get("duration", 300),
            temp=p.get("temp", 36.5), humi=p.get("humi", 50),
            stage=p.get("stage", 2)))
    # ---- 床垫生理 ----
    elif key == "mattress_add_data":
        _store(ctx, biz.use_mattress_data.add_data(
            p["username"], ts, hr=p.get("hr", 70), resp=p.get("resp", 16),
            status=p.get("status", 1), quality=p.get("quality", 80),
            sbp=p.get("sbp", 120), dbp=p.get("dbp", 80)))
    elif key == "mattress_add_hrv":
        _store(ctx, biz.use_mattress_data.add_hrv(
            p["username"], ts, hrv=p.get("hrv", 45), quality=p.get("quality", 80)))
    elif key == "mattress_add_sleep_stage":
        _store(ctx, biz.use_mattress_data.add_sleep_stage(
            p["username"], ts, stage=p.get("stage", 2)))
    elif key == "mattress_get":
        _store(ctx, getattr(biz.use_mattress_data, p["getter"])(p["username"], ts))
    elif key == "mattress_add_history_data":
        _store(ctx, biz.use_mattress_data.add_history_data(
            p["username"], ts, hr=p.get("hr", 70), resp=p.get("resp", 16),
            status=p.get("status", 1), quality=p.get("quality", 80)))
    elif key == "mattress_add_history_hrv":
        _store(ctx, biz.use_mattress_data.add_history_hrv(
            p["username"], ts, hrv=p.get("hrv", 45), quality=p.get("quality", 80)))
    elif key == "mattress_add_history_sleep_stage":
        _store(ctx, biz.use_mattress_data.add_history_sleep_stage(
            p["username"], ts, stage=p.get("stage", 2)))
    elif key == "mattress_clear":
        _store(ctx, biz.use_mattress_data.clear_data(p["username"], p.get("ts", -1)))
    elif key == "mattress_clear_history":
        _store(ctx, biz.use_mattress_data.clear_history_data(p["username"], p.get("ts", -1)))
    # ---- 跌倒/趴睡 ----
    elif key == "fall_init":
        _store(ctx, biz.use_fall_check.init(p["username"]))
    elif key == "fall_add_stage":
        _store(ctx, biz.use_fall_check.add_stage(
            p["username"], ts if ts is not None else 0, p.get("stage", 2)))
    elif key == "fall_check":
        _store(ctx, biz.use_fall_check.fall_check(
            p["username"], ts if ts is not None else 0, p.get("status", 0)))
    elif key == "fall_clear":
        _store(ctx, biz.use_fall_check.clear(p["username"]))
    elif key == "prone_add":
        _store(ctx, biz.use_settings.add_prone_sleeping(
            p["username"], ts if ts is not None else 0,
            duration=p.get("duration", 300)))
    elif key == "prone_check":
        _store(ctx, biz.use_settings.get_prone_sleeping_count(p["username"]))
    # ---- 状态统计 ----
    elif key == "get_status_statistic":
        biz.use_status_statistic.init(p["username"])
        _store(ctx, biz.use_status_statistic.get_status_statistic(p["username"]),
               append=True)
    elif key == "init_status_statistic":
        biz.use_status_statistic.init(p["username"])
    elif key == "add_cache_status":
        _store(ctx, biz.use_status_statistic.add_cache(
            p["username"], int(p["ts_s"]), int(p["ts_e"]),
            stage=p.get("stage", 0)))
    elif key == "get_status_info":
        _store(ctx, biz.use_status_statistic.get_status_statistic(p["username"]),
               append=True)
    # ---- 设置 ----
    elif key == "set_timezone":
        _store(ctx, biz.use_settings.set_timezone(p["username"], p.get("tz", 8)))
    elif key == "set_sync_time":
        _store(ctx, biz.use_settings.set_sync_time(p["username"], p["ts_list"]))
    elif key == "get_used_clothes":
        _store(ctx, biz.use_calorie.get_used_clothes(p["username"], ts))
    elif key == "get_timezone":
        _store(ctx, biz.use_settings.get_timezone(p["username"]))
    elif key == "set_clothes_type":
        _store(ctx, biz.use_settings.set_clothes_type(p["username"], p["clothes_type"]))
    elif key == "set_params":
        _store(ctx, biz.use_settings.set_params(
            p["username"], int(p["code"]), float(p["value"])))
    elif key == "humi_to_comfort":
        _store(ctx, biz.use_settings.get_humi_to_comfort_level(int(p["humi"])))
    elif key == "update_user_info":
        _store(ctx, biz.use_settings.update_user_info(
            p["username"], gender=p.get("gender", p.get("sex", 0)),
            age=p.get("age", 25), height=p.get("height", 170),
            weight=p.get("weight", 65)))
    elif key == "call_rpc":
        method = p["method"]
        kwargs = {k: v for k, v in p.items() if k != "method"}
        for k in ("ts", "ts_s", "ts_e"):
            if k in kwargs and isinstance(kwargs[k], str) and kwargs[k].startswith("@"):
                off = int(kwargs[k][1:]) if len(kwargs[k]) > 1 else 0
                kwargs[k] = ctx["vars"]["base_ts"] + off
        _store(ctx, getattr(biz.api, method)(**kwargs))

    # ---------------- 断言动作 ----------------
    elif key == "assert_value":
        actual = ctx["result"]
        if hasattr(actual, "value"):
            actual = actual.value
        _check(p["op"], actual, p["value"], "assert_value")
    elif key == "assert_field":
        _check(p["op"], _get_field(ctx["result"], p["field"]), p["value"],
               "assert_field(%s)" % p["field"])
    elif key == "assert_range":
        v = _get_field(ctx["result"], p["field"])
        assert p["min"] <= v <= p["max"], \
            "assert_range(%s)：期望 [%s,%s]，实际 %r" % (p["field"], p["min"], p["max"], v)
    elif key == "assert_code":
        v = ctx["result"].value if hasattr(ctx["result"], "value") else ctx["result"]
        assert v == p["value"], "assert_code：期望 %r，实际 %r" % (p["value"], v)
    elif key == "assert_ok":
        v = ctx["result"].value if hasattr(ctx["result"], "value") else ctx["result"]
        assert v == 0, "期望 ret=0，实际 %r" % v
    elif key == "assert_not_negative":
        v = ctx["result"].value if hasattr(ctx["result"], "value") else ctx["result"]
        assert v >= 0, "期望 ret>=0，实际 %r" % v
    elif key == "assert_version":
        ver = ctx["result"].value if hasattr(ctx["result"], "value") else ctx["result"]
        assert ver == p.get("expected", EXPECTED_VERSION), \
            "版本期望 %r，实际 %r" % (p.get("expected"), ver)
    elif key == "assert_sleep_ok":
        _SLEEP_ASSERT.assert_sleep_ok(ctx["result"], min_stages=p.get("min_stages", 1))
    elif key == "assert_sleep_distribution":
        _SLEEP_ASSERT.assert_sleep_distribution(ctx["result"])
    elif key == "assert_sleep_no_data":
        _SLEEP_ASSERT.assert_sleep_no_data(ctx["result"])
    elif key == "assert_status_sorted":
        _STATUS_ASSERT.assert_sorted(ctx["result"])
    elif key == "assert_len":
        v = ctx["result"] if "field" not in p else _get_field(ctx["result"], p["field"])
        assert len(v) == p["value"], "assert_len：期望 %d，实际 %d" % (p["value"], len(v))
    else:
        raise ValueError("未知步骤关键字：%r（详见根 conftest.py 词汇表）" % key)


# ==========================================================================
# YAML 用例收集器
# ==========================================================================
def pytest_collect_file(parent, file_path):
    if file_path.suffix in (".yaml", ".yml") and file_path.name.startswith("test_"):
        return YamlFile.from_parent(parent, path=file_path)
    return None


class YamlFile(pytest.File):
    def collect(self):
        with open(str(self.path), encoding="utf-8") as f:
            docs = [d for d in yaml.safe_load_all(f) if d]
        cases = []
        for doc in docs:
            cases.extend(doc if isinstance(doc, list) else [doc])
        for i, case in enumerate(cases):
            if not isinstance(case, dict) or "name" not in case:
                raise ValueError("%s 第 %d 条用例缺 name" % (self.path, i + 1))
            yield YamlItem.from_parent(self, name=str(case["name"]), case=case)


class YamlItem(pytest.Item):
    def __init__(self, *, case, **kwargs):
        super().__init__(**kwargs)
        self.case = case

    def runtest(self):
        ctx = {
            "result": None,
            "results": [],
            "vars": {"base_ts": int(time.time() // 60 * 60 * 1000)},
        }
        try:
            ensure_server()
        except Exception:
            pass
        # 已知缺陷核验点：在报告里标注"当前行为是bug，期望修复"
        self._attach_known_bug_note()
        try:
            import allure
            for step in self.case.get("steps", []):
                key = next(iter(step.keys())) if isinstance(step, dict) else "?"
                p = step.get(key, {}) if isinstance(step, dict) else {}
                with allure.step("执行: %s" % key):
                    try:
                        allure.attach(json.dumps(p, ensure_ascii=False, default=str),
                                      name="参数",
                                      attachment_type=allure.attachment_type.JSON)
                    except Exception:
                        pass
                    run_step(step, ctx)
                    # attach 返回值
                    try:
                        r = ctx.get("result")
                        if r is not None:
                            allure.attach(repr(r), name="返回值",
                                          attachment_type=allure.attachment_type.TEXT)
                    except Exception:
                        pass
        finally:
            self._attach_sleep_figures(ctx)

    def _attach_known_bug_note(self):
        """对已知缺陷核验用例，在 Allure 里 attach 说明。"""
        name = self.name or ""
        notes = {
            "AGLW-8-11": "【已知缺陷 VFLM-13】未初始化用户直接 AddData，当前返回 0（成功）且数据真的写入。"
                         "期望修复：未初始化用户写操作应返回负值错误码(-5)，不写入数据。",
            "AGLW-8-12": "【已知缺陷 VFLM-15】username 无长度限制，1000 字符也接受。"
                         "期望修复：应限制 username 长度（≤256），超长应拒绝。",
        }
        for tag, note in notes.items():
            if tag in name:
                try:
                    import allure
                    allure.attach(note, name="已知缺陷说明",
                                  attachment_type=allure.attachment_type.TEXT)
                    allure.dynamic.label("bug", tag)
                except Exception:
                    break

    @staticmethod
    def _is_sleep_obj(o) -> bool:
        return hasattr(o, "stages") and hasattr(o, "score")

    def _attach_sleep_figures(self, ctx):
        """把睡眠结果画成 hypnogram，attach 到 Allure 供人工审核。"""
        try:
            import allure
            from core.utils.sleep_plot import plot_sleep_hypnogram
        except Exception:
            return
        objs = []
        for o in ctx.get("results", []):
            if self._is_sleep_obj(o):
                objs.append(o)
        if not objs and self._is_sleep_obj(ctx.get("result")):
            objs.append(ctx["result"])
        for i, s in enumerate(objs):
            png = plot_sleep_hypnogram(s, title="睡眠分期图 #%d" % (i + 1))
            if png:
                try:
                    allure.attach.file(png, name="睡眠分期图 #%d" % (i + 1),
                                       attachment_type=allure.attachment_type.PNG)
                except Exception:
                    pass

    def repr_failure(self, excinfo):
        return "YAML 用例失败 [%s]\n%s" % (self.name, excinfo.value)

    def reportinfo(self):
        return self.path, 0, "yaml: %s" % self.name
