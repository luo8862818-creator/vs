from flask import Flask, jsonify, request
import os
import json

app = Flask(__name__)
app.url_map.strict_slashes = False

# === 数据文件路径 ===
DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "get_history.json")

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "msg": "操作成功",
        "code": 200,
        "data": [
            {
                "targetID": "hr",
                "targetName": "心率",
                "abnormal": 0,
                "dataList": [
                    {"sn": "1111", "time": 1648582552000, "data": [76], "normal": 0},
                    {"sn": "1111", "time": 1948582553001, "data": [80], "normal": 0}
                ]
            }
        ]
    }

# === 关键路由（兼容所有大小写） ===
@app.route("/medical/data/getHistory", methods=["GET"])
@app.route("/medical/data/getHistory/", methods=["GET"])
@app.route("/medical/data/gethistory", methods=["GET"])
@app.route("/medical/data/gethistory/", methods=["GET"])
def get_history():
    print("[mock] getHistory endpoint triggered")
    data = load_data()
    return jsonify(data), 200

# 健康检查接口
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

@app.errorhandler(404)
def not_found(e):
    return jsonify({"code": 404, "msg": "Not Found"}), 404

if __name__ == "__main__":
    print("[mock] Flask app running at http://127.0.0.1:5000")
    print("[mock] Registered routes:")
    for rule in app.url_map.iter_rules():
        print("  ", rule)
    app.run(host="127.0.0.1", port=5000, debug=False)
