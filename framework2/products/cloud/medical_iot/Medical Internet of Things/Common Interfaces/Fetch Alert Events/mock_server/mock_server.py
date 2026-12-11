from flask import Flask, jsonify
import json
import os

app = Flask(__name__)

@app.route("/medical/data/getPersonAlarmList", methods=["GET"])
def get_person_alarm_list():
    """返回模拟的人员告警列表数据"""
    file_path = os.path.join(os.path.dirname(__file__), "mock_data.json")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify(data)

@app.route("/health", methods=["GET"])
def health():
    return "ok", 200

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8899)
