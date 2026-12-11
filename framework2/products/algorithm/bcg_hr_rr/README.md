# 睡眠分析算法测试项目

这是一个基于 Python + Pytest + Allure 的分层自动化测试框架，用于验证衣物传感器睡眠分析算法的正确性。框架采用经典的分层架构设计，实现了数据与脚本分离、配置与代码分离，支持多环境和多算法版本测试。

### Quick Start（快速开始）

```bash
# 1. 克隆项目
git clone <repository-url>
cd test_build

# 2. 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. 放置算法DLL到 libs/ 目录

# 4. 运行测试并生成报告
python run_test.py --report --open
```

---

## 一、框架分层架构详解（通用测试框架视角）

### 1.1 架构分层图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        测试执行层 (Test Execution)                     │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐ │
│  │  run_test.py    │  │   pytest        │  │   pytest.ini            │ │
│  │  统一测试入口   │  │  测试执行引擎   │  │  pytest配置（如allure） │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        测试用例层 (Test Cases)                         │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    tests/test_business/                            │ │
│  │  ┌─────────────────────────────────────────────────────────────┐  │ │
│  │  │  test_sleep.yaml  - YAML格式测试用例，支持自定义步骤编排    │  │ │
│  │  └─────────────────────────────────────────────────────────────┘  │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                    测试钩子层 (Test Hooks / conftest)                  │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    conftest.py                                    │ │
│  │  - pytest_yaml_run_step: YAML步骤解析与执行                       │ │
│  │  - pytest_collection_modifyitems: Allure标题设置                  │ │
│  │  - 测试用例缓存机制: 跨步骤数据传递                                │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        业务封装层 (Business Layer)                     │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    core/business/                                  │ │
│  │  ┌──────────────────────┐  ┌───────────────────────────────────┐  │ │
│  │  │  sleep_biz.py        │  │  其他业务模块（卡路里、舒适度等） │  │ │
│  │  │  睡眠业务逻辑封装    │  └───────────────────────────────────┘  │ │
│  │  └──────────────────────┘                                        │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        API封装层 (API Layer)                          │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    core/api/                                       │ │
│  │  ┌──────────────────┐  ┌──────────────────────────────────────┐   │ │
│  │  │ vs_dll_api.py    │  │ dll_structs.py - DLL结构体定义       │   │ │
│  │  │ 底层DLL接口封装   │  └──────────────────────────────────────┘   │ │
│  │  └──────────────────┘                                             │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        数据模型层 (Model Layer)                        │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    core/model/                                     │ │
│  │  ┌──────────────────┐  ┌──────────────────┐                       │ │
│  │  │ sleep_info.py    │  │ status.py        │                       │ │
│  │  │ 睡眠数据模型     │  │ 状态数据模型     │                       │ │
│  │  └──────────────────┘  └──────────────────┘                       │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        工具层 (Utils Layer)                            │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    core/utils/                                     │ │
│  │  ┌─────────────┐ ┌───────────┐ ┌──────────────┐                   │ │
│  │  │sleep_util.py│ │logger.py  │ │assert_util.py│                   │ │
│  │  │睡眠数据处理 │ │日志工具   │ │断言工具      │                   │ │
│  │  └─────────────┘ └───────────┘ └──────────────┘                   │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        数据层 (Data Layer)                            │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                    datas/                                          │ │
│  │  ┌──────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────────┐ │ │
│  │  │ sleep/   │ │ walk/   │ │ run/    │ │ lie/    │ │ quiet/     │ │ │
│  │  │ 睡眠数据 │ │ 步行数据│ │ 跑步数据│ │ 躺姿数据│ │ 安静数据   │ │ │
│  │  └──────────┘ └─────────┘ └─────────┘ └─────────┘ └────────────┘ │ │
│  └───────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        配置与依赖层 (Config & Dependencies)            │
│  ┌──────────────┐  ┌──────────┐  ┌─────────────────────────────────┐  │
│  │ config.yaml  │  │ libs/    │  │ requirements.txt               │  │
│  │ 全局配置文件 │  │ 算法DLL  │  │ Python依赖清单                  │  │
│  └──────────────┘  └──────────┘  └─────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

### 1.2 各层详细说明及经典代码设计

#### 1.2.1 API封装层（core/api/）

**作用**：最底层的接口封装，直接与算法DLL交互，提供类型安全的API调用。

**经典代码设计**：

```python
# core/api/vs_dll_api.py - 底层DLL接口封装模式
class VSAlgorithmApi:
    def __init__(self, dll_path: str = "./libs/libcalorie_alg_for_python.dll"):
        self.dll = cdll.LoadLibrary(dll_path)
        self._register_all_funcs()  # 自动注册所有DLL导出函数
    
    def _register_func(self, dll, func_name, argtypes=None, restype=None):
        """统一的函数注册机制，自动处理缺失函数"""
        func = getattr(dll, func_name)
        func.argtypes = argtypes
        func.restype = restype
    
    def vsCalorieGetSleepInfoAPI(self, username: str) -> SleepInfo:
        """类型安全的API调用，自动处理字符串编码转换"""
        info = SleepInfo()
        self.dll.vsCalorieGetSleepInfoAPI(self._to_cstr(username), byref(info))
        return info
```

**设计用途**：
- **类型安全**：通过 ctypes 指定参数类型和返回值类型，避免运行时类型错误
- **编码统一**：`_to_cstr`/`_from_cstr` 自动处理 Python 字符串与 C 字符串的转换
- **缺失检测**：`_register_func` 自动检测缺失的DLL函数，避免运行时崩溃
- **接口隔离**：业务层无需关心DLL调用细节，降低耦合

---

#### 1.2.2 业务封装层（core/business/）

**作用**：封装完整的业务流程，将底层API组合成有业务意义的操作。

**经典代码设计**：

```python
# core/business/sleep_biz.py - 业务流程封装模式
class SleepBusiness:
    def __init__(self, alg):
        self.alg = alg
        self.sleep_util = SleepUtil()
    
    def get_sleep_for_clothes(self, username: str, file_path: str) -> SleepData:
        """完整的二代标签睡眠分析流程"""
        # 1. 读取数据
        data_info = self.sleep_util.read_tag_data_for_csv(file_path)
        
        # 2. 初始化算法
        self.alg.vsCalorieInitSleepAlgAPI(username)
        
        # 3. 添加数据（循环调用底层API）
        for i in range(1, len(data_info['ts'])-1):
            self.alg.vsCalorieAddSleepStageAPI(username, "1", ...)
        
        # 4. 获取结果
        info = self.alg.vsCalorieGetSleepInfoAPI(username)
        
        # 5. 清理资源
        self.alg.vsCalorieClearSleepAlgAPI(username)
        
        return SleepData(info)
```

**设计用途**：
- **流程封装**：将复杂的多步API调用封装为单一业务方法
- **资源管理**：确保算法初始化和清理成对出现，避免资源泄漏
- **数据转换**：自动将原始DLL返回值转换为业务友好的数据模型
- **日志追踪**：继承Logger类，自动记录业务操作日志

---

#### 1.2.3 测试钩子层（conftest.py）

**作用**：实现pytest扩展点，解析YAML测试用例并执行自定义步骤。

**经典代码设计**：

```python
# conftest.py - YAML步骤解析与执行
def pytest_yaml_run_step(item):
    # 测试用例级别的缓存机制
    if not hasattr(item, "_case_cache"):
        item._case_cache = {"result": None, "results": []}
    cache = item._case_cache
    
    step = item.current_step
    
    # 业务动作解析（以睡眠分析为例）
    if "get_sleep_for_clothes" in step:
        params = step["get_sleep_for_clothes"]
        with allure.step(f"执行: 获取睡眠信息(二代标签)"):
            allure.attach(str(params), name="参数", attachment_type=allure.attachment_type.JSON)
            cache["result"] = vs_api.use_sleep.get_sleep_for_clothes(
                username=params["username"], 
                file_path=params["file_path"]
            )
            cache["results"].append(cache["result"])
    
    # 断言动作解析
    if "assert_bedtime_and_wakeup" in step:
        with allure.step(f"断言: 睡眠时间对比"):
            actual_info = cache["results"][-2]  # 文件名提取的时间
            alg_info = cache["results"][-1]     # 算法计算的时间
            result, bedtime_error, wakeup_error, error_detail = sleep_util.assert_bedtime_and_wakeup(actual_info, alg_info)
            allure.attach(error_detail, name="睡眠时间误差详情", attachment_type=allure.attachment_type.TEXT)
            assert result
```

**设计用途**：
- **YAML驱动测试**：测试用例与代码分离，业务人员也能编写测试
- **步骤缓存**：`_case_cache` 实现跨步骤数据传递，支持复杂断言
- **Allure集成**：自动生成测试步骤和附件，提升报告可读性
- **断言增强**：支持自定义断言逻辑，如睡眠时间误差范围验证

---

#### 1.2.4 工具层（core/utils/）

**作用**：提供与业务无关的通用工具函数，支撑测试执行。

**经典代码设计**：

```python
# core/utils/sleep_util.py - 数据处理工具
class SleepUtil:
    def get_bedtime_and_wakeup_info(self, filename):
        """从文件名自动提取睡眠时间段"""
        start_ts_match = re.search(r'start_ts=(\d+)', filename)
        end_ts_match = re.search(r'end_ts=(\d+)', filename)
        start_ts = int(start_ts_match.group(1)) * 1000 if start_ts_match else 0
        end_ts = int(end_ts_match.group(1)) * 1000 if end_ts_match else 0
        return {
            'bedtime': self.ts_to_datetime(start_ts),
            'wakeup': self.ts_to_datetime(end_ts)
        }
    
    def assert_bedtime_and_wakeup(self, actual_info, alg_info):
        """带误差范围的睡眠时间断言"""
        error_threshold = 30 * 60  # 30分钟误差允许
        bedtime_diff = abs((actual_bedtime_dt - alg_bedtime_dt).total_seconds())
        wakeup_diff = abs((actual_wakeup_dt - alg_wakeup_dt).total_seconds())
        return (bedtime_diff <= error_threshold) and (wakeup_diff <= error_threshold)
```

**设计用途**：
- **数据提取**：从文件名自动解析关键信息，减少测试用例配置
- **智能断言**：支持带误差范围的数值断言，符合实际测试场景
- **格式转换**：时间戳与人类可读时间的双向转换
- **日志集成**：继承Logger，自动记录工具函数调用

---

#### 1.2.5 数据模型层（core/model/）

**作用**：定义测试数据结构，统一数据表示。

**设计用途**：
- **数据标准化**：将DLL返回的结构体转换为Python对象
- **属性封装**：提供友好的属性访问方式
- **序列化支持**：便于在测试报告中展示

---

#### 1.2.6 测试执行层（run_test.py）

**作用**：提供统一的测试执行入口，封装复杂的测试命令。

**经典代码设计**：

```python
# run_test.py - 统一测试入口
class SuiteRunner:
    def run(self, args):
        # 1. 清理旧结果
        if args.clean:
            self.clean_old_results()
        
        # 2. 执行测试
        tests_passed = self.run_tests()
        
        # 3. 生成报告
        if args.report:
            self.generate_allure_report()
            if args.open:
                self.open_report()
```

**设计用途**：
- **命令行友好**：提供简洁的命令行参数，降低使用门槛
- **流程自动化**：一键完成测试执行、报告生成、报告打开
- **结果统计**：提供测试进度和结果统计

---

## 二、项目结构

```
backend_clothes/
├── core/                      # 核心测试代码（分层架构）
│   ├── api/                   # API层 - 与算法DLL交互
│   │   ├── __init__.py
│   │   ├── dll_structs.py     # DLL结构体定义
│   │   └── vs_dll_api.py      # DLL API封装
│   ├── business/              # 业务封装层（测试用）
│   │   ├── __init__.py
│   │   └── sleep_biz.py       # 睡眠业务操作封装
│   ├── model/                 # 数据模型
│   │   ├── __init__.py
│   │   ├── sleep_info.py      # 睡眠数据模型
│   │   └── status.py          # 状态模型
│   ├── utils/                 # 测试工具函数
│   │   ├── __init__.py
│   │   ├── sleep_util.py      # 睡眠数据处理工具
│   │   ├── logger.py          # 日志工具
│   │   └── assert_util.py     # 断言工具
│   └── __init__.py
├── datas/                     # 测试数据目录（数据与脚本分离）
│   ├── sleep/                 # 睡眠数据文件（CSV/TXT）
│   ├── walk/                  # 步行测试数据
│   ├── run/                   # 跑步测试数据
│   ├── lie/                   # 躺姿测试数据
│   └── quiet/                 # 安静测试数据
├── libs/                      # 算法DLL库
│   └── libcalorie_alg_for_python.dll
├── logs/                      # 测试日志
├── report/                    # Allure测试报告
├── tests/                     # 测试用例
│   ├── test_business/         # 业务测试用例（YAML格式）
│   │   └── test_sleep.yaml
│   └── test_dll/              # DLL接口测试（Python格式）
│       └── test_dll.py
├── conftest.py                # pytest插件 - 自定义测试步骤处理
├── pytest.ini                 # pytest配置
├── run_test.py                # 测试执行主脚本
└── requirements.txt           # 依赖清单
```

## 三、核心功能

### 3.1 睡眠信息获取
- **二代标签睡眠分析** (`get_sleep_for_clothes`) - 处理CSV/TXT格式的二代标签睡眠数据
- **床垫睡眠分析** (`get_sleep_for_mattress`) - 处理床垫传感器数据
- **SC01一代标签睡眠分析** (`get_sleep_for_sc01`) - 处理一代标签睡眠数据

### 3.2 唤醒事件检测
- **唤醒事件判断** (`get_awake_event`) - 判断用户是否从睡眠中醒来

### 3.3 运动数据测试
- **步数获取** (`get_steps`) - 获取运动步数
- **运动强度** (`get_intensity`) - 获取运动强度
- **运动状态** (`get_status`) - 获取运动姿态状态

### 3.4 测试断言工具
- **睡眠时间断言** (`assert_bedtime_and_wakeup`) - 验证算法计算的睡眠时间与实际时间是否在误差范围内（默认30分钟）
- **唤醒事件断言** (`assert_awake_event`) - 验证算法检测的唤醒事件是否与预期一致
- **通用断言** (`assert_eq`, `assert_ge`, `assert_le`, `assert_ne`) - 支持等于、大于等于、小于等于、不等于断言

---

## 四、测试用例格式

使用 YAML 格式定义测试用例，支持自定义测试步骤编排：

```yaml
---
name: 获取睡眠信息(二代标签)
steps:
  - get_bedtime_and_wakeup_info: {filename: "./datas/sleep/xxx.csv"}
  - get_sleep_for_clothes: {username: "test_user", file_path: "./datas/sleep/xxx.csv"}
  - assert_bedtime_and_wakeup: {}
```

### 4.1 支持的测试步骤

| 步骤名称 | 说明 | 参数 |
|---------|------|------|
| `get_bedtime_and_wakeup_info` | 从文件名提取睡眠时间 | `filename`: 数据文件路径 |
| `get_sleep_for_clothes` | 获取二代标签睡眠信息 | `username`, `file_path` |
| `get_sleep_for_mattress` | 获取床垫睡眠信息 | `username`, `file_path` |
| `get_sleep_for_sc01` | 获取SC01睡眠信息 | `username`, `file_path` |
| `get_awake_event_label` | 获取唤醒事件标签 | `filename` |
| `get_awake_event` | 检测唤醒事件 | `username`, `file_path` |
| `get_steps` | 获取运动步数 | `sr`: 采样率, `path`: 数据文件路径 |
| `get_intensity` | 获取运动强度 | `sr`, `path` |
| `get_realtime_intensity` | 获取实时运动强度 | `sr`, `path` |
| `get_status` | 获取运动姿态状态 | `sr`, `path`, `level`(可选), `is_fall`(可选) |
| `get_lie_status` | 获取躺姿状态 | `sr`, `path`, `level`(可选) |
| `assert_eq` | 断言相等 | 期望值 |
| `assert_ge` | 断言大于等于 | 期望值 |
| `assert_le` | 断言小于等于 | 期望值 |
| `assert_ne` | 断言不等于 | 期望值 |
| `assert_bedtime_and_wakeup` | 断言睡眠时间 | 无（自动对比前两步结果） |
| `assert_awake_event` | 断言唤醒事件 | 无（自动对比前两步结果） |

### 4.2 测试数据格式

#### 睡眠数据文件命名规则
```
{date}-{device_id}-{user_name}-start_ts={timestamp}-end_ts={timestamp}-final.csv
示例: 2025-12-11-4852001D0100-章孝岩-start_ts=1765473180-end_ts=1765497300-final.csv
```

#### 唤醒事件数据文件命名规则
```
awake_event_lie_duration_{lie_ms}_walk_duration_{walk_ms}_step_max_num_{max_step}_{label}.txt
示例: awake_event_lie_duration_1800000_walk_duration_60000_step_max_num_None_0.txt
```

---

## 五、Git Clone 后快速上手指南（开发者视角）

### 5.1 环境准备

**步骤1：克隆项目**
```bash
git clone <repository-url>
cd test_build
```

**步骤2：创建虚拟环境**
```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# 或使用 conda
conda create -n sleep_test python=3.13
conda activate sleep_test
```

**步骤3：安装依赖**
```bash
pip install -r requirements.txt
```

**步骤4：安装 Allure 命令行工具**
```bash
# Windows (需管理员权限，使用 scoop)
scoop install allure

# 或手动下载 Allure 并添加到系统 PATH
# 下载地址: https://github.com/allure-framework/allure2/releases
```

### 5.2 准备算法库

**步骤1：获取算法 DLL**
- 从研发团队获取最新的算法 DLL 文件
- 文件名为：`libcalorie_alg_for_python.dll`

**步骤2：放置 DLL 文件**
```bash
# 将 DLL 文件复制到 libs/ 目录
copy path/to/libcalorie_alg_for_python.dll libs/
```

**步骤3：验证 DLL 路径**
- 默认路径：`./libs/libcalorie_alg_for_python.dll`
- 如需修改，编辑 `core/api/vs_dll_api.py`

### 5.3 准备测试数据

**步骤1：了解数据目录结构**
```
datas/
├── sleep/    # 睡眠数据（CSV/TXT格式）
├── walk/     # 步行数据（ACC格式）
├── run/      # 跑步数据（ACC格式）
├── lie/      # 躺姿数据（ACC格式）
└── quiet/    # 安静数据（ACC格式）
```

**步骤2：添加测试数据**
- 将测试数据文件复制到对应目录
- 确保文件名符合命名规则

### 5.4 添加测试用例

**步骤1：查看现有测试用例**
```bash
cat tests/test_business/test_sleep.yaml
```

**步骤2：添加新测试用例**
编辑 `tests/test_business/test_sleep.yaml`，添加新的测试用例：

```yaml
---
name: 获取睡眠信息(新测试数据)
steps:
  - get_bedtime_and_wakeup_info:
      filename: "./datas/sleep/your_new_data.csv"
  - get_sleep_for_clothes:
      username: "test_user"
      file_path: "./datas/sleep/your_new_data.csv"
  - assert_bedtime_and_wakeup: {}
```

### 5.5 运行测试

**方式一：使用 pytest 直接运行**
```bash
# 运行所有睡眠测试，显示详细输出
pytest tests/test_business/test_sleep.yaml -v -s

# 运行指定测试用例
pytest tests/test_business/test_sleep.yaml::获取睡眠信息(二代标签) -v -s

# 运行所有测试（包括DLL测试）
pytest tests/ -v -s
```

**方式二：使用 run_test.py 脚本（推荐）**
```bash
# 查看帮助信息
python run_test.py --help

# 执行测试（不生成报告）
python run_test.py

# 执行测试并生成 Allure 报告
python run_test.py --report

# 执行测试、生成报告并自动打开浏览器
python run_test.py --report --open

# 清理旧结果后执行测试
python run_test.py --clean --report
```

### 5.6 查看测试结果

**终端输出示例**：
```
【睡眠时间误差统计】
  入睡时间误差: 15.30 分钟
  清醒时间误差: 12.45 分钟
  综合结果: 通过
```

**Allure 报告**：
- 报告位置：`report/allure-html/index.html`
- 包含详细的测试步骤、参数、返回值和误差详情

---

## 六、研发自测快速指南（使用者视角）

### 6.1 收到项目包后

**步骤1：解压项目**
- 将项目压缩包解压到任意目录
- 目录结构如下：
```
test_build/
├── core/          # 核心代码（无需修改）
├── datas/         # 测试数据（可替换）
├── libs/          # 算法DLL（需替换为最新版本）
├── tests/         # 测试用例（可修改）
├── run_test.py    # 测试入口（直接运行）
└── requirements.txt
```

### 6.2 配置环境

**步骤1：安装 Python**
- 确保安装 Python 3.13+
- 下载地址：https://www.python.org/downloads/

**步骤2：安装依赖**
```bash
cd test_build
pip install -r requirements.txt
```

**步骤3：安装 Allure（可选）**
```bash
# Windows
scoop install allure
```

### 6.3 更新算法库

**步骤1：替换 DLL 文件**
- 将最新的 `libcalorie_alg_for_python.dll` 复制到 `libs/` 目录
- 覆盖原有文件

### 6.4 更新测试数据（可选）

**步骤1：替换测试数据**
- 将新的测试数据文件复制到 `datas/sleep/` 目录
- 确保文件名符合命名规则

**步骤2：更新测试用例**
- 编辑 `tests/test_business/test_sleep.yaml`
- 修改 `filename` 和 `file_path` 指向新的数据文件

### 6.5 运行测试

**方式一：一键运行（推荐）**
```bash
# 双击 run_test.py 或在终端执行
python run_test.py --report --open
```

**方式二：简化命令**
```bash
# 仅运行测试，查看终端输出
python run_test.py

# 运行测试并生成报告
python run_test.py --report
```

### 6.6 查看结果

**终端输出**：
- 绿色表示测试通过，红色表示失败
- 显示每个测试用例的睡眠时间误差

**Allure 报告**（浏览器自动打开）：
- **Overview**：测试结果概览
- **Categories**：按状态分类的测试用例
- **Suites**：测试套件详情
- **Graphs**：测试趋势图表

### 6.7 常见问题排查

**Q1：DLL 加载失败**
```
错误信息: ImportError: DLL load failed while importing ...
```
**解决**：检查 `libs/libcalorie_alg_for_python.dll` 是否存在，或尝试使用绝对路径。

**Q2：测试数据读取失败**
```
错误信息: FileNotFoundError: [Errno 2] No such file or directory: ...
```
**解决**：检查测试用例中的文件路径是否正确，确保数据文件已放置在正确位置。

**Q3：睡眠时间断言失败**
```
错误信息: AssertionError: 睡眠时间断言失败
```
**解决**：检查算法输出是否在预期的30分钟误差范围内，或调整误差阈值（修改 `core/utils/sleep_util.py` 中的 `error_threshold`）。

**Q4：Allure 报告无法生成**
```
错误信息: 'allure' 不是内部或外部命令
```
**解决**：安装 Allure 命令行工具并添加到系统 PATH。

---

## 七、依赖环境

### 7.1 Python版本
- Python 3.13+

### 7.2 依赖库
```
pytest>=8.4.2
allure-pytest>=2.15.0
anyio>=4.12.1
pytest-mock>=3.15.1
pytest-yaml-sanmu>=1.1.3
langsmith>=0.7.16
numpy>=1.26.0
pyyaml>=6.0.1
```

### 7.3 安装依赖
```bash
pip install -r requirements.txt
```

---

## 八、代码规范

- 模块名：小写下划线分隔（如 `sleep_util.py`）
- 类名：大驼峰（如 `SleepBusiness`）
- 函数名：小写下划线分隔（如 `get_sleep_for_clothes`）
- 日志级别：DEBUG、INFO、WARNING、ERROR

---

## 九、许可证

内部测试项目，仅供测试使用。

