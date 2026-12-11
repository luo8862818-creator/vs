from flask import Flask, request, jsonify
import yaml

app = Flask(__name__)

# 加载 YAML 模拟数据
with open("response_data.yaml", "r", encoding="utf-8") as f:
    mock_data = yaml.safe_load(f)

@app.route("/medical/data/export", methods=["POST"])
def export_data():
    data_type = request.args.get("type")
    print(f"📦 接收到请求参数 type={data_type}")
    if data_type not in ["1", "2", "3"]:
        return jsonify({"code": 400, "msg": "无效的 type 参数"}), 400

    response = mock_data["export_response"]
    print(f"✅ 返回响应: {response}")
    return jsonify(response)

if __name__ == "__main__":
    print("🚀 Mock Server 启动中 ... http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
