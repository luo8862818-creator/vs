#!/usr/bin/env python3
"""
Mock Server - 模拟接口 /medical/common/getSet
增强点：
- 提供 /health 健康检查
- 未匹配路径返回 JSON 格式 404（避免 HTML 404 导致 tests response.json() 报错）
- 日志记录请求
"""
from flask import Flask, jsonify, request
import yaml
import os
import logging
from datetime import datetime

app = Flask(__name__)

# 日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MockServer")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "getSet_response.yaml")

def load_mock_data():
    if not os.path.exists(DATA_FILE):
        logger.error("响应数据文件不存在: %s", DATA_FILE)
        raise FileNotFoundError(DATA_FILE)
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

@app.before_request
def log_request_info():
    logger.info("收到请求 %s %s from %s | args=%s", request.method, request.path, request.remote_addr, dict(request.args))

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "time": datetime.utcnow().isoformat() + "Z"}), 200

@app.route('/medical/common/getSet', methods=['GET'])
def get_set():
    try:
        data = load_mock_data()
        return jsonify(data), 200
    except Exception as e:
        logger.exception("加载 mock 数据失败")
        return jsonify({"msg": "Mock数据加载失败", "error": str(e)}), 500

# Catch-all for other paths -> return JSON 404 (so tests don't crash when reading response.json())
@app.errorhandler(404)
def handle_404(e):
    logger.warning("未匹配路由, 返回 JSON 404: %s", request.path)
    return jsonify({
        "msg": "Not Found",
        "code": 404,
        "path": request.path,
        "note": "This mock server returns JSON for missing endpoints to avoid HTML 404 in tests."
    }), 404

if __name__ == '__main__':
    logger.info("🚀 Mock Server 启动中... 地址: http://127.0.0.1:5000")
    # host=0.0.0.0 以便网络可达；调试信息由 logger 打印
    app.run(host='0.0.0.0', port=5000)
