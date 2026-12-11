# -*- coding: utf-8 -*-
"""把睡眠结果画成 hypnogram，供 Allure 人工审核。

stage 编码（对齐服务端）：
  0=清醒, 1=REM, 2=浅睡, 3=深睡
"""
from __future__ import annotations

import os
import tempfile
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

# 中文字体
for f in ["Microsoft YaHei", "SimHei", "DejaVu Sans"]:
    try:
        font_manager.findfont(f, fallback_to_default=False)
        plt.rcParams["font.sans-serif"] = [f]
        break
    except Exception:
        continue
plt.rcParams["axes.unicode_minus"] = False


_STAGE_NAMES = ["清醒", "快速眼动", "浅睡", "深睡"]
_STAGE_COLOR = ["#FF7043", "#AB47BC", "#64B5F6", "#1565C0"]
_STAGE_Y = {0: 3, 1: 2, 2: 1, 3: 0}  # 纵轴位置：深睡在最下


def plot_sleep_hypnogram(sleep, title: str = "睡眠分期图") -> str:
    """画 hypnogram，返回 png 文件绝对路径。失败返回空串。"""
    if sleep is None or not getattr(sleep, "stages", None):
        return ""
    try:
        stages = sorted(sleep.stages, key=lambda s: s.start_ts)
        if not stages:
            return ""

        # 全部转成秒
        segments = []
        for s in stages:
            stage = s.stage
            if stage not in _STAGE_Y:
                continue
            segments.append({
                "stage": stage,
                "start_sec": s.start_ts / 1000.0,
                "stop_sec": s.stop_ts / 1000.0,
            })
        if not segments:
            return ""

        t_min = min(s["start_sec"] for s in segments)
        t_max = max(s["stop_sec"] for s in segments)
        if t_max <= t_min:
            return ""

        fig, ax = plt.subplots(figsize=(14, 5), dpi=150)

        # 画分段
        for seg in segments:
            y = _STAGE_Y[seg["stage"]]
            dur = seg["stop_sec"] - seg["start_sec"]
            ax.broken_barh(
                [(seg["start_sec"], dur)],
                (y - 0.4, 0.8),
                facecolors=_STAGE_COLOR[seg["stage"]],
                edgecolors="white",
                linewidth=0.5,
            )

        # 坐标轴
        padding = (t_max - t_min) * 0.02
        ax.set_xlim(t_min - padding, t_max + padding)
        ax.set_ylim(-0.5, 3.5)
        ax.set_yticks([0, 1, 2, 3])
        ax.set_yticklabels(["深睡", "浅睡", "快速眼动", "清醒"])

        # X 轴时间标签
        num_ticks = min(8, max(len(segments), 2))
        tick_positions = [t_min + i * (t_max - t_min) / max(num_ticks - 1, 1)
                          for i in range(num_ticks)]
        ax.set_xticks(tick_positions)
        time_labels = []
        for t in tick_positions:
            dt = datetime.fromtimestamp(t)
            time_labels.append(dt.strftime("%H:%M"))
        ax.set_xticklabels(time_labels, rotation=45, ha="right", fontsize=8)

        # 标题：带入睡时间
        bedtime = datetime.fromtimestamp(sleep.sleep_ts / 1000.0).strftime("%Y-%m-%d %H:%M")
        ax.set_title(f"睡眠阶段图 - 入睡 {bedtime} (得分: {sleep.score})")
        ax.set_xlabel("时间")
        ax.set_ylabel("睡眠阶段")
        ax.grid(True, alpha=0.3, axis="x")

        # 统计信息文本框
        stats = f"睡眠时长: {sleep.sleep_duration/60000:.1f} 分钟\n"
        stats += f"睡眠得分: {sleep.score} 分\n"
        stats += f"深睡: {sleep.deep_duration/60000:.1f}分钟 ({sleep.deep_percent*100:.1f}%)\n"
        stats += f"浅睡: {sleep.light_duration/60000:.1f}分钟 ({sleep.light_percent*100:.1f}%)\n"
        stats += f"快速眼动: {sleep.rem_duration/60000:.1f}分钟 ({sleep.rem_percent*100:.1f}%)\n"
        stats += f"清醒次数: {sleep.awake_count} | 翻身: {sleep.turn_over_num} | 体动: {sleep.body_movement_num}"
        ax.text(0.02, 0.98, stats, transform=ax.transAxes,
                fontsize=8, verticalalignment="top",
                bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))

        # 图例
        legend = [Patch(facecolor=_STAGE_COLOR[i], label=_STAGE_NAMES[i]) for i in range(4)]
        ax.legend(handles=legend, loc="upper right", fontsize=8)

        plt.tight_layout()

        fd, path = tempfile.mkstemp(suffix=".png", prefix="sleep_")
        os.close(fd)
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        return path
    except Exception:
        try:
            plt.close(fig)
        except Exception:
            pass
        return ""
