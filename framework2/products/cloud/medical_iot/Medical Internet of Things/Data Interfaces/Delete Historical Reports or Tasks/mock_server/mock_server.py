#!/usr/bin/env python3
"""
Flask Mock Server 模拟接口 deleteTaskReport
"""
from flask import Flask, request, jsonify
import yaml
import os
import logging

app = Flask(__name__)

# 日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MockServer")

# 读取yaml响应数据
def load_response():
    path = os.path.join(os.path.dirname(__file__), 'data', 'deleteTaskReport.yaml')
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)['response']

@app.route('/medical/common/deleteTaskReport', methods=['GET'])
def delete_task_report():
    id_ = request.args.get('id')
    file_url = request.args.get('fileUrl')
    logger.info(f"收到请求: id={id_}, fileUrl={file_url}")

    resp_data = load_response()
    logger.info(f"返回响应: {resp_data}")
    return jsonify(resp_data)


if __name__ == '__main__':
    logger.info("🚀 Mock Server 启动中...")
    app.run(host='0.0.0.0', port=5000)
