from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'person_info_list.json')

@app.route('/medical/data/getPersonInfoList', methods=['GET'])
def get_person_info_list():
    sn = request.args.get('sn')
    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # 可根据 sn 参数定制过滤逻辑，这里简单返回所有数据
    return jsonify(data)

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
