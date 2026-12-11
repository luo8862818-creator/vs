#!/usr/bin/env python3
"""
Mock服务器 - 模拟接口 /medical/data/add
"""
from flask import Flask, request, jsonify
import yaml
import os
import logging

app = Flask(__name__)

# 配置日志
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# 获取项目根路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")


@app.route("/medical/data/add", methods=["POST"])
def add_data():
    # 加载响应数据
    with open(os.path.join(DATA_DIR, "response_data.yaml"), "r", encoding="utf-8") as f:
        response_data = yaml.safe_load(f)

    req_data = request.get_json()
    logging.info(f"收到请求数据：{req_data}")

    return jsonify(response_data)


if __name__ == "__main__":
    logging.info("🚀 Mock Server 启动中...")
    app.run(host="0.0.0.0", port=5000)
