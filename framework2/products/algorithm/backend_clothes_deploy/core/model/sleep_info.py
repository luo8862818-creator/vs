# -*- coding: utf-8 -*-
"""睡眠综合信息数据类（SleepInfoResponse 友好封装）。"""
from __future__ import annotations

from typing import List


class SleepStageItem:
    """SleepStageInfo 单段。"""

    def __init__(self, s):
        self.start_ts = int(s.start_ts)
        self.stop_ts = int(s.stop_ts)
        self.stage = int(s.stage)
        self.turn_over_num = int(s.turn_over_num)
        self.temp = float(s.temp)
        self.steps = int(s.steps)
        self.awake_num = int(s.awake_num)
        self.body_move_num = int(s.body_move_num)

    def __repr__(self) -> str:
        return "SleepStageItem(stage=%d [%d,%d])" % (
            self.stage, self.start_ts, self.stop_ts)


class SleepInfoData:
    """SleepInfoResponse 友好封装。

    ret=0 时 info 有效；ret!=0 时 info 无意义。
    *_percent 为 0~1；*_duration/sleep_ts/awake_ts 均为毫秒。
    """

    def __init__(self, reply):
        self.ret = int(reply.ret)
        info = reply.info
        self.score = int(info.score)
        self.sleep_ts = int(info.sleep_ts)
        self.awake_ts = int(info.awake_ts)
        self.sleep_duration = int(info.sleep_duration)
        self.awake_count = int(info.awake_count)
        self.awake_percent = float(info.awake_percent)
        self.rem_percent = float(info.rem_percent)
        self.light_percent = float(info.light_percent)
        self.deep_percent = float(info.deep_percent)
        self.awake_duration = int(info.awake_duration)
        self.rem_duration = int(info.rem_duration)
        self.light_duration = int(info.light_duration)
        self.deep_duration = int(info.deep_duration)
        self.turn_over_num = int(info.turn_over_num)
        self.body_movement_num = int(info.body_movement_num)
        self.stages: List[SleepStageItem] = [
            SleepStageItem(s) for s in info.sleep_stage_list]

    @property
    def ok(self) -> bool:
        return self.ret == 0

    @property
    def has_sleep(self) -> bool:
        """是否真的输出了睡眠（ret=0 且 score>0 且有时长/阶段）。"""
        return (self.ret == 0 and self.score > 0
                and self.sleep_duration > 0 and len(self.stages) > 0)

    def __repr__(self) -> str:
        return ("SleepInfoData(ret=%d score=%d stages=%d dur=%dms "
                "deep=%.2f light=%.2f rem=%.2f awake=%.2f)"
                % (self.ret, self.score, len(self.stages), self.sleep_duration,
                   self.deep_percent, self.light_percent, self.rem_percent,
                   self.awake_percent))
