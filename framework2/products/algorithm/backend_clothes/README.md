# 睡眠分析算法测试项目

这是一个基于 Python 的测试项目，用于验证衣物传感器睡眠分析算法的正确性，包括二代标签睡眠分析、床垫睡眠分析、唤醒事件检测等功能的测试。

## 项目结构

```
backend_clothes/
├── core/                      # 核心测试代码
│   ├── api/                   # API层 - 与算法DLL交互
│   │   ├── __init__.py
│   │   ├── dll_structs.py     # DLL结构体定义
│   │   └── vs_dll_api.py      # DLL API封装
│   ├── business/              # 业务封装层（测试用）
│   │   ├── sleep_biz.py       # 睡眠业务操作封装
│   │   ├── calorie_biz.py     # 卡路里计算封装
│   │   └── ...               # 其他业务模块
│   ├── model/                 # 数据模型
│   │   ├── sleep_info.py      # 睡眠数据模型
│   │   ├── status.py          # 状态模型
│   │   └── ...
│   ├── utils/                 # 测试工具函数
│   │   ├── sleep_util.py      # 睡眠数据处理工具
│   │   ├── logger.py          # 日志工具
│   │   └── assert_util.py     # 断言工具
│   └── __init__.py
├── datas/                     # 测试数据目录
│   ├── sleep/                 # 睡眠数据文件（CSV/TXT）
│   ├── walk/                  # 步行测试数据
│   ├── run/                   # 跑步测试数据
│   ├── fall/                  # 跌倒测试数据
│   └── ...
├── libs/                      # 算法DLL库
│   └── libcalorie_alg_for_python.dll
├── logs/                      # 测试日志
├── report/                    # Allure测试报告
├── tests/                     # 测试用例
│   └── test_business/         # 业务测试用例（YAML格式）
├── conftest.py                # pytest插件 - 自定义测试步骤处理
└── pytest.ini                 # pytest配置
```

## 核心功能

### 1. 睡眠信息获取
- **二代标签睡眠分析** (`get_sleep_for_clothes`) - 处理CSV格式的二代标签睡眠数据
- **床垫睡眠分析** (`get_sleep_for_mattress`) - 处理床垫传感器数据

### 2. 唤醒事件检测
- **唤醒事件判断** (`get_awake_event`) - 判断用户是否从睡眠中醒来

### 3. 测试断言工具
- **睡眠时间断言** (`assert_bedtime_and_wakeup`) - 验证算法计算的睡眠时间与实际时间是否在误差范围内

## 测试用例格式

使用 YAML 格式定义测试用例，支持自定义测试步骤：

```yaml
---
name: 获取睡眠信息(二代标签)
steps:
  - get_bedtime_and_wakeup_info: {filename: "./datas/sleep/xxx.csv"}
  - get_sleep_for_clothes: {username: "test_user", file_path: "./datas/sleep/xxx.csv"}
  - assert_bedtime_and_wakeup: {}
```

### 支持的测试步骤

| 步骤名称 | 说明 | 参数 |
|---------|------|------|
| `get_bedtime_and_wakeup_info` | 从文件名提取睡眠时间 | `filename`: 数据文件路径 |
| `get_sleep_for_clothes` | 获取二代标签睡眠信息 | `username`, `file_path` |
| `get_sleep_for_mattress` | 获取床垫睡眠信息 | `username`, `file_path` |
| `get_awake_event_label` | 获取唤醒事件标签 | `filename` |
| `get_awake_event` | 检测唤醒事件 | `username`, `file_path` |
| `assert_bedtime_and_wakeup` | 断言睡眠时间 | 无（自动对比前两步结果） |
| `assert_awake_event` | 断言唤醒事件 | 无（自动对比前两步结果） |

## 测试数据格式

### 睡眠数据文件命名规则
```
{名字缩写}_{日期}_{设备MAC}_start_ts={入睡时间戳}-end_ts={起床时间戳}.csv
示例: zxy_20251211_4852001d0100_start_ts=1765473180-end_ts=1765497300.csv
```

## 运行测试

### 基本命令
```bash
# 运行所有测试
python -m pytest tests/test_business/test_sleep.yaml -v

# 运行指定测试用例
python -m pytest tests/test_business/test_sleep.yaml::获取睡眠信息(二代标签) -v

# 生成Allure报告
python -m pytest tests/test_business/test_sleep.yaml --alluredir=report/allure-results

# 查看Allure报告
allure serve report/allure-results
```

## 依赖环境

### Python版本
- Python 3.13+

### 依赖库
```
pytest>=8.4.2
allure-pytest>=2.15.0
anyio>=4.12.1
pytest-mock>=3.15.1
pytest-yaml>=1.1.3
langsmith>=0.7.16
```

### 安装依赖
```bash
pip install -r requirements.txt
```

## 关键代码说明

### conftest.py - 自定义测试步骤处理
- 实现 `pytest_yaml_run_step` 钩子函数
- 支持自定义YAML测试步骤解析
- 维护测试用例间的缓存机制

### sleep_biz.py - 睡眠业务封装
- 封装与算法DLL的交互逻辑
- 提供统一的睡眠信息获取接口
- 支持二代标签和床垫两种数据源

### sleep_util.py - 测试工具
- `get_bedtime_and_wakeup_info`: 从文件名提取睡眠时间段
- `assert_bedtime_and_wakeup`: 断言睡眠时间误差（默认60分钟）

## 测试使用指南

### 1. 准备算法库
将最新的算法 DLL 文件放置到 `libs/` 目录下，例如：
```
libs/
└── libcalorie_alg_for_python.dll
```

### 2. 配置算法库路径
编辑 `core/api/vs_dll_api.py`，确保 DLL 路径正确：
```python
class VSAlgorithmApi:
    def __init__(self, dll_path: str = "./libs/libcalorie_alg_for_python.dll"):
```

### 3. 添加测试用例
编辑 `tests/test_business/test_sleep.yaml`，按照现有格式添加或修改测试用例：

**修改现有测试用例（只需修改文件路径）：**
```yaml
---
name: 获取睡眠信息(二代标签)
steps:
  - get_bedtime_and_wakeup_info:
      filename: "./datas/sleep/your_file.csv"
  - get_sleep_for_clothes:
      username: "test_user"
      file_path: "./datas/sleep/your_file.csv"
  - assert_bedtime_and_wakeup: {}
```

**添加新测试用例（复制粘贴修改文件路径）：**
```yaml
---
name: 获取睡眠信息(新测试用例)
steps:
  - get_bedtime_and_wakeup_info:
      filename: "./datas/sleep/new_data.csv"
  - get_sleep_for_clothes:
      username: "test_user"
      file_path: "./datas/sleep/new_data.csv"
  - assert_bedtime_and_wakeup: {}
```

### 4. 运行测试

**方式一：使用 pytest 直接运行**
```bash
# 运行所有睡眠测试，显示详细输出
pytest tests/test_business/test_sleep.yaml -v -s

# 运行指定测试用例
pytest tests/test_business/test_sleep.yaml::获取睡眠信息(二代标签) -v -s
```

**方式二：使用 run_test.py 脚本（推荐）**
```bash
# 执行测试并生成 Allure 报告
python run_test.py --report

# 执行测试、生成报告并自动打开
python run_test.py --report --open
```

### 5. 查看测试结果
- **终端输出**：显示每个测试用例的睡眠时间误差统计
- **Allure 报告**：包含详细的误差详情附件

### 注意事项
- 目前只封装了**睡眠相关**的测试功能（二代标签、床垫、唤醒事件）
- 其他业务模块（卡路里计算、舒适度分析等）仅为框架占位，暂未实现具体功能
- 测试数据文件命名需遵循规则：`{名字缩写}_{日期}_{设备MAC}_start_ts={入睡时间戳}-end_ts={起床时间戳}.csv`

## 代码规范

- 模块名：小写下划线分隔（如 `sleep_util.py`）
- 类名：大驼峰（如 `SleepBusiness`）
- 函数名：小写下划线分隔（如 `get_sleep_for_clothes`）
- 日志级别：DEBUG、INFO、WARNING、ERROR

## 许可证

内部测试项目，仅供测试使用。

