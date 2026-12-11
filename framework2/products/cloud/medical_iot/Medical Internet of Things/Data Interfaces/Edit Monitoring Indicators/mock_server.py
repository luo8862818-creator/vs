#!/usr/bin/env python3
"""
Mock服务器 - 模拟接口 /medical/common/updateMonitorTargetList
"""
from flask import Flask, jsonify, request
import yaml
import logging
import os

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "monitor_target_list.yaml")


@app.route("/medical/common/updateMonitorTargetList", methods=["POST"])
def update_monitor_target_list():
    """模拟更新监测指标列表接口"""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    logging.info("收到请求: %s", request.json)
    logging.info("返回响应: %s", data["response"])
    return jsonify(data["response"]), 200


@app.route("/medical/common/getMonitorTargetList", methods=["GET"])
def get_monitor_target_list():
    """方便测试时查看目标配置"""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return jsonify(data["targets"]), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
