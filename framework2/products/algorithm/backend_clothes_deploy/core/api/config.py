# -*- coding: utf-8 -*-
"""全局路径/地址配置（唯一入口，对标 backend_clothes/core/api/dll_config.py）。

业务封装与所有测试脚本统一从这里取路径，与当前工作目录无关。
切换版本/地址只改这里，或用环境变量覆盖。
"""
import os

# 项目根目录（core/api/config.py -> core/api -> core -> 项目根）
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

# 被测服务发布目录（含 python/、alg/、proto/）
RELEASE_DIR = os.environ.get(
    "CLOTHES_RELEASE_DIR",
    os.path.join(PROJECT_ROOT, "releases", "v1.2.37"))

# pb2 生成文件目录
PB2_DIR = os.path.join(RELEASE_DIR, "python")

# gRPC 服务地址
ADDR = os.environ.get("CLOTHES_ADDR", "127.0.0.1:50051")

# 被测服务启动脚本
SERVER_PY = os.path.join(PB2_DIR, "server.py")

# 算法库期望版本
EXPECTED_VERSION = "1.2.37"

# ---- 测试数据目录（datas/，与 release 解耦） ----
DATAS_DIR = os.path.join(PROJECT_ROOT, "datas")
CLOTHES_SLEEP_DIR = os.path.join(DATAS_DIR, "second_generation_label")
CLOTHES_NOMAL_DIR = os.path.join(CLOTHES_SLEEP_DIR, "nomal")
CLOTHES_NOBODY_DIR = os.path.join(CLOTHES_SLEEP_DIR, "nobody")
MATTRESS_DIR = os.path.join(DATAS_DIR, "sleep_band")
MATTRESS_NIGHT_DIR = os.path.join(DATAS_DIR, "mattress_night")
MATTRESS_PROCESSED_DIR = os.path.join(DATAS_DIR, "mattress_processed")

# 默认 MAC
DEFAULT_MAC = "AA:BB:CC:DD:EE:FF"

# 时间戳单位：本服务全部毫秒；数据集文件里是秒，加载时 ×1000
MS_PER_SECOND = 1000
# 床垫睡眠数据段固定时长 2 分钟
MATTRESS_SEGMENT_MS = 120 * 1000
# 衣服睡眠数据相邻记录默认间隔 10 分钟
CLOTHES_SEGMENT_MS = 600 * 1000
