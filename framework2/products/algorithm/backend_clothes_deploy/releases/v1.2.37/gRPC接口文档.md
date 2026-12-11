# Calorie 算法 gRPC 服务接口文档（通用版）

> 适用于任意语言客户端（Java / Python / Go / C++ / Node.js 等）。
> 算法库版本：`1.2.37`
> 协议定义文件：`proto/calorie_alg.proto`
> 文档版本：`v1.0`（2026-11-05）

---

## 一、服务概览

| 项目 | 说明 |
|------|------|
| 服务名 | `calorie_alg.CalorieAlgService` |
| 协议 | gRPC over HTTP/2，Protobuf 3 序列化 |
| 默认监听 | `0.0.0.0:50051`（客户端默认连 `127.0.0.1:50051`） |
| proto 文件 | `proto/calorie_alg.proto` |
| Java 包名 | `com.vs.calorie_alg` |
| Java 外部类 | `CalorieAlgProto` |
| 服务反射 | 已启用，可用 `grpcurl` 直接枚举，无需本地 proto |
| RPC 数量 | 93 个（全部为 Unary，无流式接口） |
| 鉴权 | 无（内网明文调用） |

---

## 二、接入方式

### 2.1 获取 proto 与服务描述

```bash
# 服务端已开启反射，可直接列出服务与方法
grpcurl -plaintext 127.0.0.1:50051 list
grpcurl -plaintext 127.0.0.1:50051 describe calorie_alg.CalorieAlgService
```

### 2.2 生成客户端代码

将 `proto/calorie_alg.proto` 放入各自工程的 proto 目录，使用对应语言的 protoc 插件生成：

| 语言 | 生成插件 | 典型命令 |
|------|----------|----------|
| Java | `protoc-gen-grpc-java` | `protoc --java_out=... --grpc-java_out=... calorie_alg.proto` |
| Python | `grpcio-tools` | `python -m grpc_tools.protoc -I proto --python_out=. --grpc_python_out=. proto/calorie_alg.proto` |
| Go | `protoc-gen-go` + `protoc-gen-go-grpc` | `protoc --go_out=... --go-grpc_out=... calorie_alg.proto` |
| C++ | `protoc` + `grpc_cpp_plugin` | `protoc --cpp_out=... --grpc_out=... calorie_alg.proto` |
| Node.js | `grpc-tools` | `grpc_tools_node_protoc --js_out=... --grpc_out=... calorie_alg.proto` |

### 2.3 Python 调用示例

```python
import grpc
import calorie_alg_pb2 as pb
import calorie_alg_pb2_grpc as pb_grpc

channel = grpc.insecure_channel("127.0.0.1:50051")
stub = pb_grpc.CalorieAlgServiceStub(channel)

# 版本
print(stub.GetVersion(pb.UserRequest()).value)

# 初始化用户
print(stub.InitAlg(pb.InitAlgRequest(username="user001")).value)

# 上报数据（ts 为毫秒）
stub.AddData(pb.AddDataRequest(
    username="user001", mac="AA:BB:CC:DD:EE:FF",
    ts=1760000000000, temp=36.5, humi=50,
    status=1, steps=100, intensity=10, realtime_intensity=5))

# 查询
print(stub.GetCalories(pb.UserRequest(username="user001")).value)
```

### 2.4 Java 调用示例

```java
ManagedChannel channel = ManagedChannelBuilder
        .forAddress("127.0.0.1", 50051)
        .usePlaintext()
        .build();
CalorieAlgServiceGrpc.CalorieAlgServiceBlockingStub stub =
        CalorieAlgServiceGrpc.newBlockingStub(channel);

StringResponse version = stub.getVersion(UserRequest.newBuilder().build());
IntResponse init = stub.initAlg(InitAlgRequest.newBuilder().setUsername("user001").build());
```

### 2.5 grpcurl 调用示例

```bash
grpcurl -plaintext -d '{"username":"user001"}' \
  127.0.0.1:50051 calorie_alg.CalorieAlgService/GetSleepInfo
```

---

## 三、通用约定

### 3.1 时间与单位

| 项目 | 约定 |
|------|------|
| 所有 `ts` / `st` / `ed` / `start_ts` / `stop_ts` | **毫秒级** Unix 时间戳 |
| 睡眠/阶段录入的 `duration` | **毫秒**，表示数据段长度；内部起始时间 = `ts - duration` |
| `SleepInfo` 中 `sleep_duration` 及各类 `*_duration` | **毫秒** |
| `*_percent`（awake/rem/light/deep） | **0~1 小数**，乘 100 得到百分比 |
| 温度 `temp` | 摄氏度 |
| 湿度 `humi` | 百分比整数 0~100 |

> 注意：`AddSleepStage`、`AddSleepStageForSC01`、`AddSleepDataForMattress` 的 `ts` 表示该数据段的**结束时间**，`duration` 表示该段长度（毫秒），算法内部按 `[ts - duration, ts]` 处理。

### 3.2 睡眠阶段枚举（`stage`）

| 值 | 含义 |
|----|------|
| 0 | 清醒（AWAKE） |
| 1 | 快速眼动（REM） |
| 2 | 浅睡（LIGHT） |
| 3 | 深睡（DEEP） |

### 3.3 状态枚举（`status`，卡路里/床垫数据用）

| 值 | 含义 |
|----|------|
| 0 | 安静 |
| 1 | 走路 |
| 2 | 跑步 |
| 3 | 躺卧 |
| 4 | 摔倒 |
| 5 | 未知 |
| 6 | 疑似摔倒 |
| 7 | 倒立 |
| 8 | 仰卧 |
| 9 | 左侧卧 |
| 10 | 右侧卧 |
| 11 | 活跃 |

### 3.4 其他枚举

| 字段 | 取值 |
|------|------|
| `gender`（SetUserInfo） | 0=未知，1=男，2=女 |
| `user_type`（SetUserType） | 0=普通用户，1=小犀牛用户 |
| `StatusInfo.status`（状态统计） | 0=安静/睡眠，1=活跃 |

### 3.5 返回码约定（`IntResponse.value`）

| 返回值 | 含义 |
|--------|------|
| 0 | 成功（RET_OK） |
| -1 | 时间戳低于下界 |
| -2 | 时间戳高于上界 |
| -3 | 时间戳过早 |
| -4 | 数据为空 |
| -5 | 未找到 MAC / 用户 |
| -6 | 数据未找到 |
| -7 | 用户名为空 |
| -8 | 时间戳间隔过小 |
| -10 | 未穿着告警 |
| -100 ~ -111 | 温度/湿度/步数/强度/状态等参数越界 |
| -255 | 算法内部异常 |

> 特殊说明：`SetParams` 成功返回 **1**，失败返回 0（与常规接口相反）。
> `AddData`、`AddHistoryData` 等上报型接口在服务端固定返回 0。
> `SleepInfoResponse.ret` 为 0 表示成功，非 0 时 `info` 内容无意义。

---

## 四、通用消息类型

### 4.1 SleepStageInfo（睡眠阶段）

| 字段 | 类型 | 说明 |
|------|------|------|
| start_ts | int64 | 阶段开始时间（毫秒） |
| stop_ts | int64 | 阶段结束时间（毫秒） |
| stage | int32 | 睡眠阶段，见 3.2 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度 |
| steps | int32 | 运动量/步数 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

### 4.2 SleepInfo（睡眠信息）

| 字段 | 类型 | 说明 |
|------|------|------|
| score | int32 | 睡眠分数（0~100） |
| sleep_ts | int64 | 入睡时间（毫秒） |
| awake_ts | int64 | 起床/清醒时间（毫秒） |
| sleep_duration | int32 | 睡眠时长（毫秒，含中段清醒，不含首尾清醒） |
| awake_count | int32 | 清醒次数 |
| awake_percent | float | 清醒占比（0~1） |
| rem_percent | float | REM 占比（0~1） |
| light_percent | float | 浅睡占比（0~1） |
| deep_percent | float | 深睡占比（0~1） |
| awake_duration | int32 | 清醒时长（毫秒） |
| rem_duration | int32 | REM 时长（毫秒） |
| light_duration | int32 | 浅睡时长（毫秒） |
| deep_duration | int32 | 深睡时长（毫秒） |
| turn_over_num | int32 | 翻身次数 |
| body_movement_num | int32 | 体动次数 |
| sleep_stage_list | repeated SleepStageInfo | 睡眠阶段列表（上限 500 条） |

### 4.3 StatusInfo（状态时段）

| 字段 | 类型 | 说明 |
|------|------|------|
| st | int64 | 起始时间（毫秒） |
| ed | int64 | 结束时间（毫秒） |
| status | int32 | 0=安静/睡眠，1=活跃 |

### 4.4 通用响应

| 消息 | 字段 | 说明 |
|------|------|------|
| IntResponse | value: int32 | 整数结果/返回码 |
| FloatResponse | value: float | 浮点结果 |
| StringResponse | value: string | 字符串结果 |
| SleepInfoResponse | ret: int32, info: SleepInfo | 睡眠查询结果，ret=0 成功 |
| StatusInfoListResponse | list: repeated StatusInfo | 状态时段列表 |

### 4.5 常用请求

| 消息 | 字段 |
|------|------|
| UserRequest | username |
| InitAlgRequest | username |
| TsRequest | username, ts |
| ClearDataRequest | username, ts |
| GetUsedClothesRequest | username, ts |
| DeleteClothesRequest | username, mac |
| SetParamsRequest | code, value |
| HumiToComfortLevelRequest | humi |
| SetUserInfoRequest | username, gender, age, height, weight |
| SetTimeZoneRequest | username, tz |
| SetSyncTimeRequest | username, ts_list (repeated int64) |
| SetUserTypeRequest | username, user_type |

### 4.6 数据上报请求

**AddDataRequest / AddHistoryDataRequest（字段相同）**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 时间戳（毫秒） |
| temp | float | 温度 |
| humi | int32 | 湿度 |
| status | int32 | 状态，见 3.3 |
| steps | int32 | 累计步数 |
| intensity | int32 | 累计运动强度 |
| realtime_intensity | int32 | 实时运动强度 |

**AddSleepStageRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 数据段结束时间（毫秒） |
| duration | int32 | 数据段长度（毫秒） |
| stage | int32 | 睡眠阶段，见 3.2 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度 |
| steps | int32 | 步数增量 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

**AddSleepStageForSC01Request**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 数据段结束时间（毫秒） |
| duration | int32 | 数据段长度（毫秒） |
| temp | float | 温度 |
| humi | int32 | 湿度 |
| steps | int32 | 步数增量 |
| strength | int32 | 运动强度 |

**AddSleepDataForMattressRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 数据段结束时间（毫秒） |
| duration | int32 | 数据段长度（毫秒），床垫通常固定 120000（2 分钟） |
| hr | int32 | 心率 |
| resp | int32 | 呼吸率 |
| status | int32 | 状态，见 3.3 |
| quality | int32 | 数据质量 |
| quiet_percent | int32 | 安静占比（0~100） |
| body_move_percent | int32 | 体动占比（0~100） |
| p1 | int32 | 预留参数 1 |
| p2 | int32 | 预留参数 2 |

**MattressAddDataRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 时间戳（毫秒） |
| hr | int32 | 心率 |
| resp | int32 | 呼吸率 |
| status | int32 | 状态 |
| quality | int32 | 数据质量 |
| sbp | int32 | 收缩压 |
| dbp | int32 | 舒张压 |

**MattressAddHrvRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 时间戳（毫秒） |
| hrv | float | HRV（SDNN） |
| quality | int32 | 数据质量 |

**MattressAddSleepStageRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 时间戳（毫秒） |
| stage | int32 | 睡眠阶段，见 3.2 |

**MattressTsRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| ts | int64 | 时间戳（毫秒）；Clear 类接口传 -1 表示清除全部 |

**AddCacheDataForStatusStatisticRequest**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| st | int64 | 时段开始（毫秒） |
| ed | int64 | 时段结束（毫秒） |
| stage | int32 | 睡眠阶段 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度 |
| steps | int32 | 步数 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

---

## 五、接口清单

### 5.1 基础信息

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| GetVersion | UserRequest | StringResponse | 获取算法库版本号（如 `1.2.37`） |

### 5.2 卡路里算法：初始化与上报

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitAlg | InitAlgRequest | IntResponse | 初始化用户算法，每个用户调用一次 |
| AddData | AddDataRequest | IntResponse | 上报实时数据 |

### 5.3 卡路里算法：实时查询

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| GetCalories | UserRequest | IntResponse | 卡路里 |
| GetSteps | UserRequest | IntResponse | 步数 |
| GetStatus | UserRequest | IntResponse | 状态 |
| GetHumi | UserRequest | IntResponse | 湿度 |
| GetTemp | UserRequest | FloatResponse | 温度 |
| GetIntensity | UserRequest | IntResponse | 运动强度 |
| GetRealtimeIntensity | UserRequest | IntResponse | 实时运动强度 |
| GetFatigue | UserRequest | IntResponse | 疲劳度 |
| GetPressure | UserRequest | IntResponse | 压力指数 |

### 5.4 卡路里算法：按时间戳查询与清理

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| GetCaloriesByTs | TsRequest | IntResponse | 指定时间的卡路里 |
| GetStepsByTs | TsRequest | IntResponse | 指定时间的步数 |
| GetStatusByTs | TsRequest | IntResponse | 指定时间的状态 |
| GetHumiByTs | TsRequest | IntResponse | 指定时间的湿度 |
| GetTempByTs | TsRequest | FloatResponse | 指定时间的温度 |
| GetIntensityByTs | TsRequest | IntResponse | 指定时间的运动强度 |
| GetRealtimeIntensityByTs | TsRequest | IntResponse | 指定时间的实时强度 |
| GetFatigueByTs | TsRequest | IntResponse | 指定时间的疲劳度 |
| GetPressureByTs | TsRequest | IntResponse | 指定时间的压力指数 |
| ClearData | ClearDataRequest | IntResponse | 清除 ts 之前的数据 |
| GetUsedClothes | GetUsedClothesRequest | StringResponse | 当前穿着衣服 MAC；无则返回空串 |

### 5.5 历史数据（缓存/补传）

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| AddHistoryData | AddHistoryDataRequest | IntResponse | 上报历史数据 |
| GetHistoryCaloriesByTs | TsRequest | IntResponse | 历史卡路里 |
| GetHistoryStepsByTs | TsRequest | IntResponse | 历史步数 |
| GetHistoryStatusByTs | TsRequest | IntResponse | 历史状态 |
| GetHistoryHumiByTs | TsRequest | IntResponse | 历史湿度 |
| GetHistoryTempByTs | TsRequest | FloatResponse | 历史温度 |
| GetHistoryIntensityByTs | TsRequest | IntResponse | 历史运动强度 |
| GetHistoryRealtimeIntensityByTs | TsRequest | IntResponse | 历史实时强度 |
| GetHistoryFatigueByTs | TsRequest | IntResponse | 历史疲劳度 |
| GetHistoryPressureByTs | TsRequest | IntResponse | 历史压力指数 |
| ClearHistoryData | ClearDataRequest | IntResponse | 清除历史数据 |

> 实时接口与历史接口的数据相互独立存储、分别查询。

### 5.6 衣物管理与通用设置

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| GetClothesNum | UserRequest | IntResponse | 衣物数量 |
| DeleteClothes | DeleteClothesRequest | IntResponse | 删除指定衣物 |
| GetAllUsernames | UserRequest | StringResponse | 全部用户名，空格分隔 |
| SetParams | SetParamsRequest | IntResponse | 设置算法参数，成功返回 1 |
| HumiToComfortLevel | HumiToComfortLevelRequest | IntResponse | 湿度转舒适度：0=舒适，1=潮湿，-1=干燥 |
| SetUserInfo | SetUserInfoRequest | IntResponse | 设置用户性别/年龄/身高/体重 |

**SetParams 参数说明**

| code | 含义 | value 范围 |
|------|------|------------|
| 1 | 穿着检测温度差阈值 | 0 ~ 255 |
| 2 | 穿着检测步数时间阈值 | 0 ~ 3,600,000（毫秒） |
| 3 | 穿着检测无数据最大时长 | 0 ~ 3,600,000（毫秒） |

### 5.7 睡眠算法（智能服装）

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitSleepAlg | UserRequest | IntResponse | 初始化睡眠算法 |
| AddSleepStage | AddSleepStageRequest | IntResponse | 添加一段睡眠数据 |
| GetSleepInfo | UserRequest | SleepInfoResponse | 获取睡眠结果 |
| ClearSleepAlg | UserRequest | IntResponse | 清除睡眠算法数据 |

调用顺序：`InitSleepAlg` → 循环 `AddSleepStage` → `GetSleepInfo` →（可选）`ClearSleepAlg`。

### 5.8 SC01 睡眠算法（一代服装）

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitSleepAlgForSC01 | UserRequest | IntResponse | 初始化 SC01 算法 |
| AddSleepStageForSC01 | AddSleepStageForSC01Request | IntResponse | 添加 SC01 数据 |
| GetSleepInfoForSC01 | UserRequest | SleepInfoResponse | 获取 SC01 睡眠结果 |
| ClearSleepAlgForSC01 | UserRequest | IntResponse | 清除 SC01 数据 |

### 5.9 跌倒二次修正算法

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitFallCheckAlg | UserRequest | IntResponse | 初始化跌倒检测 |
| AddSleepStageForFallCheck | AddSleepStageForFallCheckRequest | IntResponse | 传入睡眠阶段 |
| FallCheck | FallCheckRequest | IntResponse | 跌倒判断：0=非跌倒，1=跌倒 |
| ClearFallCheckAlg | UserRequest | IntResponse | 清除跌倒检测数据 |

**AddSleepStageForFallCheckRequest**：username, ts (int64), stage (int32)
**FallCheckRequest**：username, ts (int64), status (int32)

### 5.10 智能床垫：睡眠算法

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitSleepAlgForMattress | UserRequest | IntResponse | 初始化床垫睡眠算法 |
| AddSleepDataForMattress | AddSleepDataForMattressRequest | IntResponse | 添加床垫睡眠数据 |
| GetSleepInfoForMattress | UserRequest | SleepInfoResponse | 获取床垫睡眠结果 |
| ClearSleepAlgForMattress | UserRequest | IntResponse | 清除床垫睡眠数据 |
| GetFusedSleepInfo | UserRequest | SleepInfoResponse | 获取服装+床垫融合睡眠结果 |

### 5.11 智能床垫：实时数据

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| MattressClearData | MattressTsRequest | IntResponse | 清除 ts 之前的数据；ts=-1 清除全部 |
| MattressAddData | MattressAddDataRequest | IntResponse | 添加床垫广播数据 |
| MattressAddHrv | MattressAddHrvRequest | IntResponse | 添加 HRV |
| MattressAddSleepStage | MattressAddSleepStageRequest | IntResponse | 添加睡眠阶段 |
| MattressGetHrv | MattressTsRequest | FloatResponse | 获取 HRV |
| MattressGetHrvQuality | MattressTsRequest | IntResponse | 获取 HRV 质量 |
| MattressGetSleepStage | MattressTsRequest | IntResponse | 实时睡眠阶段 |
| MattressGetHeartRate | MattressTsRequest | IntResponse | 心率 |
| MattressGetRespRate | MattressTsRequest | IntResponse | 呼吸率 |
| MattressGetSbp | MattressTsRequest | IntResponse | 收缩压 |
| MattressGetDbp | MattressTsRequest | IntResponse | 舒张压 |
| MattressGetStatus | MattressTsRequest | IntResponse | 状态 |
| MattressGetBpRisk | MattressTsRequest | IntResponse | 血压风险指数（0~10，无数据返回 -1） |

### 5.12 智能床垫：历史数据

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| MattressClearHistoryData | MattressTsRequest | IntResponse | 清除历史数据 |
| MattressAddHistoryData | MattressAddDataRequest | IntResponse | 添加历史数据 |
| MattressAddHistoryHrv | MattressAddHrvRequest | IntResponse | 添加历史 HRV |
| MattressAddHistorySleepStage | MattressAddSleepStageRequest | IntResponse | 添加历史睡眠阶段 |
| MattressGetHistoryHrv | MattressTsRequest | FloatResponse | 历史 HRV |
| MattressGetHistoryHrvQuality | MattressTsRequest | IntResponse | 历史 HRV 质量 |
| MattressGetHistorySleepStage | MattressTsRequest | IntResponse | 历史睡眠阶段 |
| MattressGetHistoryHeartRate | MattressTsRequest | IntResponse | 历史心率 |
| MattressGetHistoryRespRate | MattressTsRequest | IntResponse | 历史呼吸率 |
| MattressGetHistorySbp | MattressTsRequest | IntResponse | 历史收缩压 |
| MattressGetHistoryDbp | MattressTsRequest | IntResponse | 历史舒张压 |
| MattressGetHistoryStatus | MattressTsRequest | IntResponse | 历史状态 |
| MattressGetHistoryBpRisk | MattressTsRequest | IntResponse | 历史血压风险指数 |

### 5.13 睡醒事件

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| GetWakeUpEvent | UserRequest | IntResponse | 1=已睡醒，0=未睡醒；事件只触发一次 |

### 5.14 状态统计算法（安静/活跃时长）

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| InitStatusStatisticAlg | UserRequest | IntResponse | 初始化 |
| AddCacheDataForStatusStatistic | AddCacheDataForStatusStatisticRequest | IntResponse | 传入一天的缓存数据 |
| GetStatusInfo | UserRequest | StatusInfoListResponse | 获取各时段安静/活跃状态 |
| ClearStatusStatisticAlg | UserRequest | IntResponse | 清理 |

### 5.15 其他设置

| RPC | 请求 | 响应 | 说明 |
|-----|------|------|------|
| SetTimeZone | SetTimeZoneRequest | IntResponse | 设置时区，如 `8` 表示 UTC+8；默认 8 |
| SetSyncTime | SetSyncTimeRequest | IntResponse | 设置当天同步时间列表，获取睡眠前调用 |
| SetUserType | SetUserTypeRequest | IntResponse | 0=普通，1=小犀牛 |
| AddProneSleeping | AddProneSleepingRequest | IntResponse | 添加趴睡事件 |
| GetProneSleepingCount | UserRequest | IntResponse | 获取趴卧次数 |

**AddProneSleepingRequest**：username, mac, ts (int64), duration (int32)

---

## 六、典型调用流程

### 6.1 卡路里/日常数据

```
InitAlg → SetUserInfo（可选） → 循环 AddData → GetCalories/GetSteps/...
                              → 按时间点查询 GetXxxByTs
```

### 6.2 智能服装睡眠

```
SetTimeZone → SetSyncTime → InitSleepAlg
→ 循环 AddSleepStage（ts=段结束毫秒, duration=段长毫秒）
→ GetSleepInfo → ClearSleepAlg
```

### 6.3 智能床垫睡眠

```
InitSleepAlgForMattress
→ 循环 AddSleepDataForMattress（duration 固定 120000 毫秒）
→ GetSleepInfoForMattress
→ 如需与服装融合：GetFusedSleepInfo
→ ClearSleepAlgForMattress
```

### 6.4 状态统计

```
InitStatusStatisticAlg
→ 循环 AddCacheDataForStatusStatistic（st/ed 毫秒）
→ GetStatusInfo
→ ClearStatusStatisticAlg
```

---

## 七、错误处理

### 7.1 gRPC 状态码

服务端注册了异常拦截器，异常统一以 `INTERNAL` 返回：

| 场景 | StatusCode | description 示例 |
|------|------------|------------------|
| 成功 | `OK` | — |
| 原生库异常（OSError / access violation） | `INTERNAL` | `native lib error: <详情>` |
| 其他服务端异常 | `INTERNAL` | `server error: <类型>: <详情>` |
| 服务不可达 | `UNAVAILABLE` | 由客户端网络产生 |

### 7.2 客户端处理建议

```python
import grpc

try:
    resp = stub.GetSleepInfo(pb.UserRequest(username="user001"))
    if resp.ret != 0:
        # 业务失败（如数据不足），info 不可用
        print("sleep alg ret:", resp.ret)
except grpc.RpcError as e:
    if e.code() == grpc.StatusCode.INTERNAL:
        # 原生库或服务端异常，记录日志并重试
        print(e.details())
    elif e.code() == grpc.StatusCode.UNAVAILABLE:
        # 服务不可达，建议重试
        pass
```

### 7.3 注意事项

1. **用户隔离**：算法按 `username` 隔离，不同用户互不影响。
2. **初始化顺序**：调用各模块上报接口前，先调用对应的 `Init*` 接口。
3. **时间戳单位**：统一毫秒；秒级时间戳需乘以 1000。
4. **duration 单位**：毫秒；传秒会导致时长缩小 1000 倍、结果失真。
5. **`AddSleepStage` / `AddSleepDataForMattress` 的 ts 是段结束时间**，不是起始时间。
6. **百分比字段**：`SleepInfo` 的 `*_percent` 为 0~1，展示时需乘 100。
7. **实时 vs 历史**：两套数据独立，查询时使用对应前缀接口。
8. **线程安全**：服务端内部串行调用原生库，客户端可多线程共享 Channel/Stub。
9. **时间序列**：上报数据应按 `ts` 单调递增，避免重复时间点。
10. **服务端异常**：`INTERNAL` 不代表参数错误，通常是原生库问题，建议重试并上报日志。

---

## 八、服务端运行与部署

### 8.1 本地运行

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

### 8.2 目录结构

```
calorie_alg_service/
├── proto/calorie_alg.proto        # 协议定义
├── alg/libs/                      # 算法库
│   ├── win/                       # Windows DLL
│   ├── linux_x86_64/              # Linux x86_64 SO
│   └── linux_aarch64/             # Linux ARM64 SO
└── python/
    ├── calorie_alg_wrapper.py     # ctypes 封装
    ├── calorie_alg_pb2.py         # protobuf 生成
    ├── calorie_alg_pb2_grpc.py    # gRPC 生成
    ├── server.py                  # 服务端
    ├── client.py                  # 示例客户端
    └── requirements.txt
```

### 8.3 部署提示

- gRPC 依赖 HTTP/2，负载均衡需选择支持 HTTP/2 的方案（Envoy、Nginx stream、gRPC 内置 LB）。
- 原生库为单实例共享，服务端已做全局串行化，多实例部署时每个实例独立加载算法库。
- 生产环境建议开启 TLS，并限制内网访问。
