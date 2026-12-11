#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock Server 模拟接口：/medical/common/uploadTask
"""

from flask import Flask, request, jsonify
import yaml
import os
import time

app = Flask(__name__)

# 读取 YAML 响应文件
def load_response():
    with open(os.path.join(os.path.dirname(__file__), 'data', 'upload_task_response.yaml'), 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)['response']

@app.route("/medical/common/uploadTask", methods=["POST"])
def upload_task():
    file = request.files.get('file')
    remark = request.form.get('remark')
    sn = request.form.get('sn')

    print(f"📦 接收到上传请求: file={file.filename if file else None}, remark={remark}, sn={sn}")
    time.sleep(0.5)

    resp = load_response()
    return jsonify(resp)

if __name__ == "__main__":
    print("🚀 Mock Server 启动中...")
    app.run(host="0.0.0.0", port=5000)
