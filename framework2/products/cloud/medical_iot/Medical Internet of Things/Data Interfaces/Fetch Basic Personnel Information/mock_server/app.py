from flask import Flask, request, jsonify
import os, yaml
from werkzeug.serving import make_server
import threading

app = Flask(__name__)

YAML_FILE = os.path.join(os.path.dirname(__file__), "mock_data.yaml")
with open(YAML_FILE, "r", encoding="utf-8") as f:
    PERSON_DATA = yaml.safe_load(f)

@app.route("/medical/common/getPersonInfo")
def get_person_info():
    sn_list = request.args.get("sn")
    if not sn_list:
        return jsonify({"msg": "缺少参数", "code": 400})
    sn_list = sn_list.split(",")
    result = []
    for sn in sn_list:
        if sn in PERSON_DATA:
            result.append(PERSON_DATA[sn])
    if len(result) == 1:
        return jsonify({"msg": "操作成功", "code": 200, "data": result[0]})
    return jsonify({"msg": "操作成功", "code": 200, "data": result})

@app.route("/health")
def health():
    return "OK"

class ServerThread(threading.Thread):
    def __init__(self, app, host="127.0.0.1", port=0):  # 端口 0 自动选择空闲端口
        threading.Thread.__init__(self)
        self.server = make_server(host, port, app)
        self.port = self.server.server_port
        self.ctx = app.app_context()
        self.ctx.push()
        self.daemon = True

    def run(self):
        print(f"🚀 Mock Server 正在运行，端口: {self.port}")
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()

def run_app():
    server = ServerThread(app)
    server.start()
    return server
