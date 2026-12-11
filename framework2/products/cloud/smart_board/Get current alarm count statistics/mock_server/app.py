from flask import Flask, jsonify
import json, os

app = Flask(__name__)

BASE = os.path.dirname(__file__)
DATA_FILE = os.path.join(BASE, "alarm_count.json")

@app.route("/vs/show/get-alarm-count", methods=["POST"])
def get_alarm_count():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify(data), 200

if __name__ == "__main__":
    host = os.environ.get("MOCK_HOST", "127.0.0.1")
    port = int(os.environ.get("MOCK_PORT", 5000))
    app.run(host=host, port=port)
