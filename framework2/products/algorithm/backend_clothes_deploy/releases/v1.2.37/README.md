# Calorie 算法 gRPC 服务

将 Calorie 睡眠/健康算法原生库（C/C++）封装为 gRPC 服务，供后台服务与多语言客户端调用。

- 算法库版本：`V1.2.37`
- 服务名：`calorie_alg.CalorieAlgService`
- 默认地址：`0.0.0.0:50051`
- 协议：gRPC over HTTP/2 + Protobuf 3
- RPC 数量：93 个（全部为 Unary）

---

## 功能模块

| 模块 | 说明 |
|------|------|
| 卡路里算法 | 实时/历史数据上报与查询（卡路里、步数、温度、湿度、强度、疲劳、压力等） |
| 睡眠算法（智能服装） | `InitSleepAlg` / `AddSleepStage` / `GetSleepInfo` / `ClearSleepAlg` |
| SC01 睡眠算法 | 一代服装睡眠接口 |
| 智能床垫睡眠 | 床垫数据喂入、睡眠分期、服装+床垫融合睡眠 |
| 智能床垫实时数据 | 心率、呼吸、HRV、血压、睡眠阶段、血压风险等查询（含历史数据） |
| 跌倒二次修正 | 睡眠阶段 + 跌倒状态修正判断 |
| 状态统计 | 一天内安静/活跃时段统计 |
| 睡醒检测 / 趴睡统计 / 用户设置 | 睡醒事件、趴卧次数、时区、用户信息、参数等 |

---

## 目录结构

```
calorie_alg_service/
├── proto/
│   └── calorie_alg.proto          # gRPC 协议定义（唯一协议来源）
├── alg/
│   └── libs/
│       ├── win/                    # Windows DLL
│       ├── linux_x86_64/           # Linux x86_64 SO
│       └── linux_aarch64/          # Linux ARM64 SO
├── python/
│   ├── calorie_alg_wrapper.py      # ctypes 封装层（结构体对齐、全局锁）
│   ├── calorie_alg_pb2.py          # protobuf 生成代码
│   ├── calorie_alg_pb2_grpc.py     # gRPC 生成代码
│   ├── server.py                   # gRPC 服务端
│   ├── client.py                   # 基础调用示例
│   ├── test_all_apis.py            # 全量接口自测
│   ├── selftest_mattress_accuracy.py  # 床垫睡眠精度自测（对比 Apple Watch）
│   ├── selftest_distribution.py    # 睡眠分布合理性自测
│   └── requirements.txt            # Python 依赖
├── datasets/                       # 自测数据集（衣服 / 床垫）
├── selftest_results/               # 自测结果输出
├── 接口示例/                        # C++ 头文件与算法接口示例
├── Dockerfile
├── docker-compose.yml
├── start_server.ps1                # Windows 启动脚本
├── start_server.sh                 # Linux 启动脚本
├── README.md
├── gRPC接口文档.md                  # 通用接口文档
├── Java后台gRPC接口文档.md           # Java 客户端对接文档
├── gRPC服务自测报告.md               # gRPC 服务自测报告
└── V1.2.37_自测报告.md               # 原始算法 DLL 自测报告
```

---

## 环境要求

- Python 3.10+
- 系统：Windows x86_64 / Linux x86_64 / Linux ARM64
- 依赖见 `python/requirements.txt`：

```
grpcio==1.84.0
grpcio-tools==1.84.0
grpcio-reflection==1.84.0
protobuf>=4.25.0,<6.0.0
```

> Linux 容器运行算法库还需要 `libstdc++6`、`libgcc-s1`、`libgomp1`（Dockerfile 已安装）。

---

## 快速开始

### Windows（PowerShell）

```powershell
.\start_server.ps1
# 自定义端口与线程数
.\start_server.ps1 -Port 50052 -Workers 20
```

脚本会自动检查 Python、安装依赖、校验算法库并启动服务。

### Linux

```bash
chmod +x start_server.sh
./start_server.sh
# 自定义
./start_server.sh -p 50052 -w 20
```

### 手动启动

```bash
cd python
pip install -r requirements.txt
python server.py --host 0.0.0.0 --port 50051 --workers 10
```

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--host` | `0.0.0.0` | 监听地址 |
| `--port` | `50051` | 监听端口 |
| `--workers` | `10` | gRPC 工作线程数 |

### Docker

```bash
# x86_64
docker build -t calorie-alg-server:latest .
docker run -d -p 50051:50051 --name calorie-alg calorie-alg-server:latest

# ARM64
docker build --build-arg ARCH=linux_aarch64 -t calorie-alg-server:latest .

# 或使用 compose
docker compose up -d
```

---

## 验证服务

服务端已启用 gRPC 反射，可直接使用 `grpcurl` 枚举：

```bash
grpcurl -plaintext 127.0.0.1:50051 list
grpcurl -plaintext 127.0.0.1:50051 describe calorie_alg.CalorieAlgService
grpcurl -plaintext -d '{"username":""}' \
  127.0.0.1:50051 calorie_alg.CalorieAlgService/GetVersion
```

Python 示例客户端：

```bash
cd python
python client.py
```

---

## 生成 / 更新 proto 代码

修改 `proto/calorie_alg.proto` 后重新生成：

```bash
cd python
python -m grpc_tools.protoc -I ../proto \
  --python_out=. --grpc_python_out=. ../proto/calorie_alg.proto
```

其他语言请参考 [gRPC接口文档.md](gRPC接口文档.md) 中的代码生成说明。

---

## 自测

启动服务后，在 `python` 目录执行：

```bash
# 全量接口测试
python test_all_apis.py

# 床垫睡眠精度（对比 Apple Watch，结果写入 selftest_results/）
python selftest_mattress_accuracy.py

# 衣服 + 床垫睡眠分布合理性
python selftest_distribution.py
```

测试结果输出到 `selftest_results/`，详细结论见 [gRPC服务自测报告.md](gRPC服务自测报告.md)。

---

## 重要约定

1. **时间戳单位**：所有 `ts` / `st` / `ed` 均为**毫秒**。
2. **`duration` 单位**：毫秒；`AddSleepStage` / `AddSleepDataForMattress` 的 `ts` 表示该数据段**结束时间**，内部按 `[ts - duration, ts]` 处理。
3. **睡眠时长字段**：`SleepInfo` 中 `sleep_duration` 及各类 `*_duration` 均为**毫秒**。
4. **占比字段**：`awake_percent` / `rem_percent` / `light_percent` / `deep_percent` 为 **0~1 小数**，展示需乘 100。
5. **睡眠阶段枚举**：0=清醒，1=REM，2=浅睡，3=深睡。
6. **用户隔离**：算法按 `username` 隔离，每个用户首次使用需调用对应模块的 `Init*` 接口。
7. **实时 vs 历史**：两套数据独立存储，查询时使用对应前缀接口。
8. **异常处理**：原生库异常统一返回 gRPC `INTERNAL`，业务失败通过 `IntResponse.value` / `SleepInfoResponse.ret` 返回。

完整字段、返回码与调用流程见 [gRPC接口文档.md](gRPC接口文档.md)。

---

## 文档导航

| 文档 | 说明 |
|------|------|
| [gRPC接口文档.md](gRPC接口文档.md) | 通用接口文档：消息定义、93 个 RPC、调用流程、错误处理 |
| [Java后台gRPC接口文档.md](Java后台gRPC接口文档.md) | Java 客户端接入（Maven、代码生成、调用示例） |
| [gRPC服务自测报告.md](gRPC服务自测报告.md) | 接口测试、精度与分布合理性自测结果 |
| [V1.2.37_自测报告.md](V1.2.37_自测报告.md) | 原始算法 DLL 自测报告 |
