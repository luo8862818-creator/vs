#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock Server 模拟接口：
GET /medical/common/getHistoryReport?sn=222
"""

from flask import Flask, request, jsonify, send_from_directory
import yaml
import logging
import os

app = Flask(__name__, static_folder=None)

# 日志配置
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("mock_server")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "get_history_report.yaml")
STATIC_ROOT = os.path.join(BASE_DIR, "static")  # 留作静态文件演示（可选）

def load_mock_data():
    if not os.path.exists(DATA_PATH):
        logger.error("Mock data file not found: %s", DATA_PATH)
        return None
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("response")


@app.route("/medical/common/getHistoryReport", methods=["GET"])
def get_history_report():
    sn = request.args.get("sn")
    mock_data = load_mock_data()
    if mock_data is None:
        return jsonify({"msg": "mock data missing", "code": 500, "data": None}), 500

    # 支持字符串或数字形式对比
    configured_sn = str(mock_data.get("data", {}).get("sn", ""))
    if sn is not None and str(sn) == configured_sn:
        logger.info("✅ 返回 mock 数据, sn=%s", sn)
        return jsonify(mock_data)
    else:
        logger.warning("❌ 未找到对应 sn: %s", sn)
        return jsonify({"msg": "未找到数据", "code": 404, "data": None}), 404


# 可选：暴露 static 文件夹（如果你想要返回 fileUrl 指向的静态资源）
@app.route("/static/<path:filename>", methods=["GET"])
def static_files(filename):
    if os.path.isdir(STATIC_ROOT):
        return send_from_directory(STATIC_ROOT, filename)
    else:
        return jsonify({"msg": "no static files configured", "code": 404}), 404


if __name__ == "__main__":
    logger.info("🚀 Mock Server 启动中... (127.0.0.1:5000)")
    # 生产环境请使用 WSGI server；此处仅用于测试
    app.run(host="127.0.0.1", port=5000)
