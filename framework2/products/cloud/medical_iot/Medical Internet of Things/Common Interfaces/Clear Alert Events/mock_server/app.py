from flask import Flask, request, jsonify
import json
import os

app = Flask(__name__)

# === 确保能正确找到 JSON 文件 ===
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
mock_path = os.path.join(BASE_DIR, "mock_data.json")

with open(mock_path, "r", encoding="utf-8") as f:
    mock_data = json.load(f)


@app.route("/medical/data/removePersonAlarm", methods=["GET"])
@app.route("/medical/data/removePersonAlarm/", methods=["GET"])  # 兼容尾斜杠
def remove_person_alarm():
    print(f"➡ 请求路径: {request.path}")
    ids = request.args.get("ids")

    if not ids:
        return jsonify(mock_data["not_found"]), 404

    valid_ids = ["3831", "4337"]
    input_ids = ids.split(",")
    print(f"➡ 请求参数 ids = {input_ids}")

    # 匹配成功返回200，否则404
    if all(i in valid_ids for i in input_ids):
        return jsonify(mock_data["success"]), 200
    else:
        return jsonify(mock_data["not_found"]), 404


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("🚀 Mock server started on http://127.0.0.1:8899 ...")
    app.run(host="127.0.0.1", port=5000)
