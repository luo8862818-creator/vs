from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

@app.route("/vs/show/get-alarms-percent", methods=["POST"])
def get_alarms_percent():
    data_file = os.path.join(os.path.dirname(__file__), "mock_data", "alarms_percent.json")
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 404


if __name__ == "__main__":
    # 启动 mock_server
    app.run(host="0.0.0.0", port=5000, debug=False)
