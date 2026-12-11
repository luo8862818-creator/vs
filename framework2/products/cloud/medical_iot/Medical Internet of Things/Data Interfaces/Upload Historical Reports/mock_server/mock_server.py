#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock服务器 - 模拟上传历史报告接口
"""
from flask import Flask, request, jsonify
import yaml
import os

app = Flask(__name__)

# 加载mock响应数据
def load_response():
    yaml_path = os.path.join(os.path.dirname(__file__), "response_data.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

@app.route("/medical/common/uploadHistoryReport", methods=["POST"])
def upload_history_report():
    """
    模拟文件上传接口
    """
    data = load_response()["uploadHistoryReport"]["response"]

    file = request.files.get("file")
    sn = request.form.get("sn")

    if not file or not sn:
        return jsonify({"msg": "缺少必要参数", "code": 400})

    # 模拟文件保存路径
    save_path = os.path.join("uploads", file.filename)
    os.makedirs("uploads", exist_ok=True)
    file.save(save_path)

    print(f"✅ 接收到文件: {file.filename}, SN: {sn}")
    return jsonify(data)

if __name__ == "__main__":
    print("🚀 Mock Server 启动中...")
    app.run(host="127.0.0.1", port=5000)
