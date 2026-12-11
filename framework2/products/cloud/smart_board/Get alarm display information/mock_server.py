from flask import Flask, jsonify
import json
import os

app = Flask(__name__)

@app.route("/vs/show/all-person-alarms", methods=["POST"])
def get_alarms():
    data_path = os.path.join(os.path.dirname(__file__), "mock_data", "alarm_data.json")
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify(data), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)