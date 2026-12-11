#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import yaml
from flask import Flask, request, jsonify
import logging
import os

app = Flask(__name__)

# 配置日志
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# 读取 YAML 响应配置
def load_yaml():
    yaml_path = os.path.join(os.path.dirname(__file__), "response.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

mock_data = load_yaml()

@app.route("/medical/common/getTaskList", methods=["GET"])
def get_task_list():
    sn = request.args.get("sn")
    logger.info(f"收到请求参数 sn={sn}")
    data = mock_data.get("getTaskList", {})
    return jsonify(data)

if __name__ == "__main__":
    logger.info("🚀 启动 Mock Server，端口 5000")
    app.run(host="127.0.0.1", port=5000)
