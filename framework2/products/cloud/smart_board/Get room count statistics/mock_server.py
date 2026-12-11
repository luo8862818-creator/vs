from flask import Flask, jsonify
import json
import os

app = Flask(__name__)

@app.route("/vs/show/get-room-count", methods=["POST"])
def get_room_count():
    data_path = os.path.join("mock_data", "get_room_count.json")
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify(data), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
