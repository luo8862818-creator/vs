# -*- coding: utf-8 -*-
"""服装睡眠业务（AGLW-3）：二代标签睡眠 + SC01 + 睡醒事件。

调用顺序（get_sleep_for_clothes 内部固化，对齐服务方 selftest_distribution）：
  read_tag_data → ClearSleepAlg → InitSleepAlg →
  for i in [1,n-1): AddSleepStage(sts差分, dur=ts[i+1]-ts[i]) →
  GetSleepInfo → ClearSleepAlg → 封装 SleepInfoData
"""
from __future__ import annotations

from core.utils.logger import Logger
from core.utils.sleep_util import load_clothes_sleep_auto
from core.model.sleep_info import SleepInfoData
from core.model.scalar_data import IntData
from core.api.config import DEFAULT_MAC


class SleepClothesBusiness(Logger):
    def __init__(self, api, mac: str = DEFAULT_MAC):
        super().__init__(log_file="logs/sleep_clothes_biz.log", log_mode="simple")
        self.api = api
        self.mac = mac

    def get_sleep_for_clothes(self, username: str, file_path: str) -> SleepInfoData:
        """跑一份衣服睡眠 txt，返回 SleepInfoData（已自动清理）。"""
        self.log_info("========== get_sleep_for_clothes ==========")
        self.log_info("username=%s file=%s" % (username, file_path))
        data = load_clothes_sleep_auto(file_path)
        n = len(data["ts"])
        assert n >= 5, "衣服数据过短：%d 行" % n

        self.api.clear_sleep_alg(username)
        self.api.init_sleep_alg(username)

        # 复刻服务方喂入：i in [1, n-1)，steps 差分，dur=ts[i+1]-ts[i]
        for i in range(1, n - 1):
            steps = data["steps"][i] - data["steps"][i - 1]
            if steps < 0:
                steps = 0
            dur = (data["ts"][i + 1] - data["ts"][i]) * 1000
            if dur < 1:
                continue
            self.api.add_sleep_stage(
                username, self.mac,
                data["ts"][i] * 1000, dur, data["stage"][i],
                data["turn_over_num"][i], data["temp"][i], steps,
                data["awake_num"][i], data["body_move_num"][i])

        resp = self.api.get_sleep_info(username)
        self.api.clear_sleep_alg(username)
        result = SleepInfoData(resp)
        self.log_info("睡眠结果：%s" % result)
        return result

    # ---- SC01 ----
    def get_sleep_for_sc01(self, username: str) -> SleepInfoData:
        self.api.clear_sleep_alg_for_sc01(username)
        self.api.init_sleep_alg_for_sc01(username)
        resp = self.api.get_sleep_info_for_sc01(username)
        self.api.clear_sleep_alg_for_sc01(username)
        return SleepInfoData(resp)

    def add_sleep_stage_sc01(self, username, ts, duration, temp=36.5,
                             humi=50, steps=0, strength=0) -> IntData:
        return IntData(self.api.add_sleep_stage_for_sc01(
            username, self.mac, ts, duration, temp, humi, steps, strength))

    # ---- 手工小数据流程（不读文件） ----
    def feed_manual_stages(self, username: str, stages, base_ms: int,
                           seg_ms: int = 600000) -> SleepInfoData:
        """喂手工构造的阶段序列，返回 GetSleepInfo 结果。"""
        self.api.clear_sleep_alg(username)
        self.api.init_sleep_alg(username)
        for i, stage in enumerate(stages):
            self.api.add_sleep_stage(
                username, self.mac, base_ms + (i + 1) * seg_ms, seg_ms,
                stage, turn_over_num=i, temp=36.5, steps=0,
                awake_num=0, body_move_num=0)
        resp = self.api.get_sleep_info(username)
        self.api.clear_sleep_alg(username)
        return SleepInfoData(resp)

    # ---- 睡醒事件 ----
    def get_wake_up_event(self, username: str) -> IntData:
        return IntData(self.api.get_wake_up_event(username))
