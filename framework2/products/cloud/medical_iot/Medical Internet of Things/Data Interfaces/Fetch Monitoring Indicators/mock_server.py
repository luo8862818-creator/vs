#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock Server 模拟接口: /medical/common/getMonitorTargetList
"""
from flask import Flask, jsonify
import yaml
import logging
import os

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 读取YAML响应数据
def load_response_data():
    with open(os.path.join(os.path.dirname(__file__), "response_data.yaml"), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

@app.route("/medical/common/getMonitorTargetList", methods=["GET"])
def get_monitor_target_list():
    data = load_response_data()
    logging.info("✅ 接口被调用：/medical/common/getMonitorTargetList")
    return jsonify(data)

if __name__ == "__main__":
    logging.info("🚀 启动 Mock Server ...")
    app.run(host="127.0.0.1", port=5000)
