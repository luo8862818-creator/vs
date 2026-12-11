#!/usr/bin/env python3
"""
Mock服务器 - 模拟 /medical/common/updateSet 接口
"""
from flask import Flask, request, jsonify
import yaml
import logging
import os

# ========== 日志配置 ==========
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("MockServer")

app = Flask(__name__)

# ========== 读取 YAML 响应数据 ==========
def load_response_data():
    yaml_path = os.path.join(os.path.dirname(__file__), "data", "update_set_response.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["response"]

response_data = load_response_data()

# ========== 模拟接口 ==========
@app.route("/medical/common/updateSet", methods=["GET"])
def update_set():
    value = request.args.get("value")
    logger.info(f"收到请求参数：value={value}")
    return jsonify(response_data), 200

if __name__ == "__main__":
    logger.info("✅ Mock Server 已启动：http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000)
