# 3.1.5 获取当前告警数量统计信息 - Mock + 测试 + Allure 报告

## 说明
- `mock_server/app.py` 返回 `mock_server/alarm_count.json` 的内容。
- `tests` 使用 `pytest` + `requests` + `allure-pytest`。
- `run_all.py` 一键启动 server、运行测试、生成 Allure 报告（若安装了 Allure CLI）。

## 快速开始
```bash
python -m venv venv
source venv/bin/activate   # Linux / macOS
# venv\Scripts\activate    # Windows
pip install -r requirements.txt
python run_all.py
