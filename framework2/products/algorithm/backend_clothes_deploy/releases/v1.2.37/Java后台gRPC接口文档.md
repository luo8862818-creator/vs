算法# Calorie 算法 gRPC 接口文档（Java 后台对接）

> 本文档面向 Java 后台开发，描述如何通过 gRPC 调用 Calorie 算法服务。
> 算法库版本：`1.2.37`
> 协议定义文件：`proto/calorie_alg.proto`
> 文档版本：`v1.1`（修复 SleepStageInfo 结构体对齐问题）

---

## 版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-11-04 | 初始版本，完成 97 个 gRPC 接口定义 |
| v1.1 | 2026-11-05 | 修复 Python ctypes 层 `SleepStageInfo` 结构体字段顺序与 8 字节对齐问题（40→48 字节），消除偶发 `access violation` 崩溃；新增 gRPC 异常拦截器，原生库异常返回 `INTERNAL` 状态码 |

---

## 一、服务概览

| 项目 | 说明 |
|------|------|
| 服务名 | `calorie_alg.CalorieAlgService` |
| 协议 | gRPC / HTTP2 (Protobuf) |
| 默认地址 | `127.0.0.1:50051` |
| 序列化 | Protocol Buffers 3 |
| 服务反射 | 已启用（可用 grpcurl 枚举） |
| Java 包名 | `com.vs.calorie_alg` |

---

## 二、Java 客户端接入

### 2.1 Maven 依赖

```xml
<dependencies>
    <dependency>
        <groupId>io.grpc</groupId>
        <artifactId>grpc-netty-shaded</artifactId>
        <version>1.62.2</version>
    </dependency>
    <dependency>
        <groupId>io.grpc</groupId>
        <artifactId>grpc-protobuf</artifactId>
        <version>1.62.2</version>
    </dependency>
    <dependency>
        <groupId>io.grpc</groupId>
        <artifactId>grpc-stub</artifactId>
        <version>1.62.2</version>
    </dependency>
    <dependency>
        <groupId>com.google.protobuf</groupId>
        <artifactId>protobuf-java</artifactId>
        <version>3.25.1</version>
    </dependency>
</dependencies>
```

### 2.2 生成 Java 代码

将 `proto/calorie_alg.proto` 放入项目 `src/main/proto/` 目录，使用 `protobuf-maven-plugin` 生成：

```xml
<build>
    <extensions>
        <extension>
            <groupId>kr.motd.maven</groupId>
            <artifactId>os-maven-plugin</artifactId>
            <version>1.7.0</version>
        </extension>
    </extensions>
    <plugins>
        <plugin>
            <groupId>org.xolstice.maven.plugins</groupId>
            <artifactId>protobuf-maven-plugin</artifactId>
            <version>0.6.1</version>
            <configuration>
                <protocArtifact>com.google.protobuf:protoc:3.25.1:exe:${os.detected.classifier}</protocArtifact>
                <pluginId>grpc-java</pluginId>
                <pluginArtifact>io.grpc:protoc-gen-grpc-java:1.62.2:exe:${os.detected.classifier}</pluginArtifact>
            </configuration>
            <executions>
                <execution>
                    <goals>
                        <goal>compile</goal>
                        <goal>compile-custom</goal>
                    </goals>
                </execution>
            </executions>
        </plugin>
    </plugins>
</build>
```

执行 `mvn compile` 后，生成 `com.vs.calorie_alg.CalorieAlgServiceGrpc` 及所有消息类。

### 2.3 创建 Channel 与 Stub

```java
import com.vs.calorie_alg.*;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;

// 建议作为单例复用
ManagedChannel channel = ManagedChannelBuilder
        .forAddress("127.0.0.1", 50051)
        .usePlaintext()          // 内网直连用明文；生产环境建议启用 TLS
        .build();

CalorieAlgServiceGrpc.CalorieAlgServiceBlockingStub stub =
        CalorieAlgServiceGrpc.newBlockingStub(channel);
```

### 2.4 调用示例

```java
// 获取算法版本
StringResponse versionResp = stub.getVersion(UserRequest.newBuilder().build());
System.out.println("version: " + versionResp.getValue());

// 初始化用户算法
IntResponse initResp = stub.initAlg(InitAlgRequest.newBuilder()
        .setUsername("user001")
        .build());
System.out.println("init ret: " + initResp.getValue());
```

---

## 三、通用消息类型

### 3.1 SleepStageInfo（睡眠阶段）

| 字段 | 类型 | 说明 |
|------|------|------|
| start_ts | int64 | 阶段起始时间戳（毫秒） |
| stop_ts | int64 | 阶段结束时间戳（毫秒） |
| stage | int32 | 睡眠阶段值 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度（摄氏度） |
| steps | int32 | 步数 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

### 3.2 SleepInfo（睡眠信息）

| 字段 | 类型 | 说明 |
|------|------|------|
| score | int32 | 睡眠分数（0-100） |
| sleep_ts | int64 | 入睡时间戳（毫秒） |
| awake_ts | int64 | 清醒时间戳（毫秒） |
| sleep_duration | int32 | 睡眠时长（毫秒） |
| awake_count | int32 | 清醒次数 |
| awake_percent | float | 清醒占比（0-1） |
| rem_percent | float | 快速眼动占比（0-1） |
| light_percent | float | 浅睡占比（0-1） |
| deep_percent | float | 深睡占比（0-1） |
| awake_duration | int32 | 清醒时长（毫秒） |
| rem_duration | int32 | 快速眼动时长（毫秒） |
| light_duration | int32 | 浅睡时长（毫秒） |
| deep_duration | int32 | 深睡时长（毫秒） |
| turn_over_num | int32 | 翻身次数 |
| body_movement_num | int32 | 体动次数 |
| sleep_stage_list | repeated SleepStageInfo | 睡眠阶段列表 |

### 3.3 StatusInfo（状态时段）

| 字段 | 类型 | 说明 |
|------|------|------|
| st | int64 | 起始时间戳（毫秒） |
| ed | int64 | 结束时间戳（毫秒） |
| status | int32 | 状态：0=安静/睡眠，1=活跃 |

### 3.4 通用响应

| 消息 | 字段 | 说明 |
|------|------|------|
| IntResponse | value (int32) | 整数返回值 |
| FloatResponse | value (float) | 浮点返回值 |
| StringResponse | value (string) | 字符串返回值 |
| SleepInfoResponse | ret (int32), info (SleepInfo) | 睡眠信息查询结果，ret=0 表示成功 |
| StatusInfoListResponse | list (repeated StatusInfo) | 状态时段列表 |

---

## 四、接口列表

### 4.1 基础信息

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| GetVersion | UserRequest | StringResponse | 获取算法库版本号 |

```java
StringResponse resp = stub.getVersion(UserRequest.newBuilder().build());
```

---

### 4.2 卡路里算法 - 初始化与上报

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitAlg | InitAlgRequest | IntResponse | 初始化用户算法，每个用户调用一次 |
| AddData | AddDataRequest | IntResponse | 上报一条实时数据 |

**AddDataRequest 字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC 地址 |
| ts | int64 | 时间戳（毫秒） |
| temp | float | 温度（摄氏度） |
| humi | int32 | 湿度（%） |
| status | int32 | 状态 |
| steps | int32 | 累计步数 |
| intensity | int32 | 累计运动强度 |
| realtime_intensity | int32 | 实时运动强度 |

```java
stub.addData(AddDataRequest.newBuilder()
        .setUsername("user001")
        .setMac("AA:BB:CC:DD:EE:FF")
        .setTs(System.currentTimeMillis())
        .setTemp(36.5f)
        .setHumi(50)
        .setStatus(1)
        .setSteps(100)
        .setIntensity(10)
        .setRealtimeIntensity(5)
        .build());
```

---

### 4.3 卡路里算法 - 实时查询（当前值）

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| GetCalories | UserRequest | IntResponse | 获取卡路里 |
| GetSteps | UserRequest | IntResponse | 获取步数 |
| GetStatus | UserRequest | IntResponse | 获取状态 |
| GetHumi | UserRequest | IntResponse | 获取湿度 |
| GetTemp | UserRequest | FloatResponse | 获取温度 |
| GetIntensity | UserRequest | IntResponse | 获取运动强度 |
| GetRealtimeIntensity | UserRequest | IntResponse | 获取实时运动强度 |
| GetFatigue | UserRequest | IntResponse | 获取疲劳度 |
| GetPressure | UserRequest | IntResponse | 获取压力指数 |

---

### 4.4 卡路里算法 - 按时间戳查询

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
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
| GetUsedClothes | GetUsedClothesRequest | StringResponse | 获取当前穿着衣服 MAC，空串表示无 |

**TsRequest / ClearDataRequest / GetUsedClothesRequest 字段：** username (string), ts (int64)

---

### 4.5 历史数据接口

> 用于缓存/补传数据，与实时接口对应，数据互不干扰。

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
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

**AddHistoryDataRequest** 字段与 `AddDataRequest` 相同。

---

### 4.6 衣物管理 & 通用设置

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| GetClothesNum | UserRequest | IntResponse | 获取衣物数量 |
| DeleteClothes | DeleteClothesRequest | IntResponse | 删除指定衣物 |
| GetAllUsernames | UserRequest | StringResponse | 获取所有用户名 |
| SetParams | SetParamsRequest | IntResponse | 设置算法参数 (code, value) |
| HumiToComfortLevel | HumiToComfortLevelRequest | IntResponse | 湿度转舒适度：0=舒适，-1=干燥，1=潮湿 |
| SetUserInfo | SetUserInfoRequest | IntResponse | 设置用户信息 |

**DeleteClothesRequest：** username (string), mac (string)
**SetParamsRequest：** code (int32), value (float)
**SetUserInfoRequest：** username (string), gender (int32), age (int32), height (float), weight (float)

---

### 4.7 睡眠算法（智能服装）

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitSleepAlg | UserRequest | IntResponse | 初始化睡眠算法 |
| AddSleepStage | AddSleepStageRequest | IntResponse | 添加睡眠阶段数据 |
| GetSleepInfo | UserRequest | SleepInfoResponse | 获取睡眠信息 |
| ClearSleepAlg | UserRequest | IntResponse | 清除睡眠算法数据 |

**AddSleepStageRequest 字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 结束时间戳（毫秒） |
| duration | int32 | 持续时长（毫秒），内部按 `[ts-duration, ts]` 处理 |
| stage | int32 | 睡眠阶段 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度 |
| steps | int32 | 步数增量 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

```java
SleepInfoResponse resp = stub.getSleepInfo(
        UserRequest.newBuilder().setUsername("user001").build());
if (resp.getRet() == 0) {
    SleepInfo info = resp.getInfo();
    System.out.println("睡眠分数: " + info.getScore());
    System.out.println("睡眠时长(毫秒): " + info.getSleepDuration()
            + " (" + (info.getSleepDuration() / 3600000.0) + " 小时)");
    for (SleepStageInfo stage : info.getSleepStageListList()) {
        System.out.println("阶段 " + stage.getStage()
                + ": " + stage.getStartTs() + " ~ " + stage.getStopTs());
    }
}
```

---

### 4.8 SC01 睡眠算法（一代服装）

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitSleepAlgForSC01 | UserRequest | IntResponse | 初始化 SC01 睡眠算法 |
| AddSleepStageForSC01 | AddSleepStageForSC01Request | IntResponse | 添加 SC01 睡眠数据 |
| GetSleepInfoForSC01 | UserRequest | SleepInfoResponse | 获取 SC01 睡眠信息 |
| ClearSleepAlgForSC01 | UserRequest | IntResponse | 清除 SC01 睡眠数据 |

**AddSleepStageForSC01Request：** username, mac, ts, duration (int32), temp (float), humi (int32), steps (int32), strength (int32)

---

### 4.9 跌倒二次修正算法

> 流程：初始化 → 循环传入睡眠阶段 → 传入跌倒状态判断 → 清理

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitFallCheckAlg | UserRequest | IntResponse | 初始化跌倒检测算法 |
| AddSleepStageForFallCheck | AddSleepStageForFallCheckRequest | IntResponse | 传入睡眠阶段 |
| FallCheck | FallCheckRequest | IntResponse | 跌倒判断，返回 0=不是跌倒，1=跌倒 |
| ClearFallCheckAlg | UserRequest | IntResponse | 清理跌倒检测数据 |

**AddSleepStageForFallCheckRequest：** username, ts (int64), stage (int32)
**FallCheckRequest：** username, ts (int64), status (int32)

---

### 4.10 智能床垫 - 睡眠算法

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitSleepAlgForMattress | UserRequest | IntResponse | 初始化床垫睡眠算法 |
| AddSleepDataForMattress | AddSleepDataForMattressRequest | IntResponse | 添加床垫睡眠数据 |
| GetSleepInfoForMattress | UserRequest | SleepInfoResponse | 获取床垫睡眠信息 |
| ClearSleepAlgForMattress | UserRequest | IntResponse | 清除床垫睡眠数据 |
| GetFusedSleepInfo | UserRequest | SleepInfoResponse | 获取融合睡眠信息（服装+床垫） |

**AddSleepDataForMattressRequest 字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| ts | int64 | 结束时间戳（毫秒） |
| duration | int32 | 持续时长（毫秒），床垫固定 120000（2 分钟） |
| hr | int32 | 心率 |
| resp | int32 | 呼吸率 |
| status | int32 | 状态 |
| quality | int32 | 质量 |
| quiet_percent | int32 | 安静占比 |
| body_move_percent | int32 | 体动占比 |
| p1 | int32 | 预留参数1 |
| p2 | int32 | 预留参数2 |

---

### 4.11 智能床垫 - 实时数据

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| MattressClearData | MattressTsRequest | IntResponse | 清除 ts 之前的数据，ts=-1 清除全部 |
| MattressAddData | MattressAddDataRequest | IntResponse | 添加床垫广播数据 |
| MattressAddHrv | MattressAddHrvRequest | IntResponse | 添加 HRV 数据 |
| MattressAddSleepStage | MattressAddSleepStageRequest | IntResponse | 添加睡眠阶段 |
| MattressGetHrv | MattressTsRequest | FloatResponse | 获取 HRV |
| MattressGetHrvQuality | MattressTsRequest | IntResponse | 获取 HRV 质量 |
| MattressGetSleepStage | MattressTsRequest | IntResponse | 获取实时睡眠阶段 |
| MattressGetHeartRate | MattressTsRequest | IntResponse | 获取心率 |
| MattressGetRespRate | MattressTsRequest | IntResponse | 获取呼吸率 |
| MattressGetSbp | MattressTsRequest | IntResponse | 获取收缩压 |
| MattressGetDbp | MattressTsRequest | IntResponse | 获取舒张压 |
| MattressGetStatus | MattressTsRequest | IntResponse | 获取状态 |
| MattressGetBpRisk | MattressTsRequest | IntResponse | 获取血压高风险指数（0-10） |

**MattressAddDataRequest：** username, mac, ts, hr (int32), resp (int32), status (int32), quality (int32), sbp (int32), dbp (int32)
**MattressAddHrvRequest：** username, mac, ts, hrv (float), quality (int32)
**MattressAddSleepStageRequest：** username, mac, ts, stage (int32)
**MattressTsRequest：** username, ts (int64)

---

### 4.12 智能床垫 - 历史数据

> 与 4.11 实时数据接口一一对应，数据互不干扰。

| RPC 方法 | 请求 | 响应 |
|----------|------|------|
| MattressClearHistoryData | MattressTsRequest | IntResponse |
| MattressAddHistoryData | MattressAddDataRequest | IntResponse |
| MattressAddHistoryHrv | MattressAddHrvRequest | IntResponse |
| MattressAddHistorySleepStage | MattressAddSleepStageRequest | IntResponse |
| MattressGetHistoryHrv | MattressTsRequest | FloatResponse |
| MattressGetHistoryHrvQuality | MattressTsRequest | IntResponse |
| MattressGetHistorySleepStage | MattressTsRequest | IntResponse |
| MattressGetHistoryHeartRate | MattressTsRequest | IntResponse |
| MattressGetHistoryRespRate | MattressTsRequest | IntResponse |
| MattressGetHistorySbp | MattressTsRequest | IntResponse |
| MattressGetHistoryDbp | MattressTsRequest | IntResponse |
| MattressGetHistoryStatus | MattressTsRequest | IntResponse |
| MattressGetHistoryBpRisk | MattressTsRequest | IntResponse |

---

### 4.13 睡醒事件

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| GetWakeUpEvent | UserRequest | IntResponse | 获取睡醒事件，1=已睡醒，0=未睡醒，事件只触发一次 |

---

### 4.14 状态统计算法（安静/活跃时长）

> 流程：初始化 → 循环传入一天缓存数据 → 获取统计结果 → 清理

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| InitStatusStatisticAlg | UserRequest | IntResponse | 初始化状态统计算法 |
| AddCacheDataForStatusStatistic | AddCacheDataForStatusStatisticRequest | IntResponse | 传入一天的缓存数据 |
| GetStatusInfo | UserRequest | StatusInfoListResponse | 获取各时段状态列表 |
| ClearStatusStatisticAlg | UserRequest | IntResponse | 清理状态统计算法数据 |

**AddCacheDataForStatusStatisticRequest 字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| username | string | 用户编号 |
| mac | string | 设备 MAC |
| st | int64 | 起始时间戳（毫秒） |
| ed | int64 | 结束时间戳（毫秒） |
| stage | int32 | 睡眠阶段 |
| turn_over_num | int32 | 翻身次数 |
| temp | float | 温度 |
| steps | int32 | 步数 |
| awake_num | int32 | 唤醒次数 |
| body_move_num | int32 | 体动次数 |

```java
StatusInfoListResponse resp = stub.getStatusInfo(
        UserRequest.newBuilder().setUsername("user001").build());
for (StatusInfo item : resp.getListList()) {
    System.out.println("时段 " + item.getSt() + " ~ " + item.getEd()
            + " 状态: " + (item.getStatus() == 0 ? "安静" : "活跃"));
}
```

---

### 4.15 其他设置

| RPC 方法 | 请求 | 响应 | 说明 |
|----------|------|------|------|
| SetTimeZone | SetTimeZoneRequest | IntResponse | 设置时区，每个用户初始化时设置一次 |
| SetSyncTime | SetSyncTimeRequest | IntResponse | 设置用户当天同步时间列表，每次获取睡眠数据前调用 |
| SetUserType | SetUserTypeRequest | IntResponse | 设置用户类型：0=普通用户，1=小犀牛用户 |
| AddProneSleeping | AddProneSleepingRequest | IntResponse | 添加趴睡事件 |
| GetProneSleepingCount | UserRequest | IntResponse | 获取趴卧次数 |

**SetTimeZoneRequest：** username, tz (float)
**SetSyncTimeRequest：** username, ts_list (repeated int64)
**SetUserTypeRequest：** username, user_type (int32)
**AddProneSleepingRequest：** username, mac, ts (int64), duration (int32，毫秒)

---

## 五、注意事项

1. **用户隔离**：算法库按 `username` 隔离数据，不同用户互不影响。
2. **初始化顺序**：调用数据上报前，需先调用对应模块的 `Init*` 接口。
3. **时间单位**：所有 `ts` 字段均为**毫秒级**时间戳；`AddSleepStage`、`AddSleepStageForSC01`、`AddSleepDataForMattress`、`AddProneSleeping` 的 `duration` 以及 `SleepInfo` 中各类 `*_duration` 均为**毫秒**。`ts` 表示数据段结束时间，内部按 `[ts-duration, ts]` 处理。
4. **线程安全**：gRPC `BlockingStub` 可多线程共享；`Channel` 建议单例复用。
5. **实时 vs 历史**：实时接口（`AddData` / `MattressAddData`）与历史接口（`AddHistoryData` / `MattressAddHistoryData`）数据独立存储，查询时也分别调用对应接口。
6. **返回值约定**：`IntResponse.value` 中，`0` 通常表示成功，负值表示异常；具体含义参考各接口说明。
7. **生产部署**：建议通过 Kubernetes / Docker Compose 部署多实例，前面挂负载均衡；gRPC 需使用支持 HTTP2 的 LB（如 gRPC 内置、Envoy、Nginx stream）。

---

## 六、服务端部署

### 6.1 目录结构

```
calorie_alg_service/
├── proto/
│   └── calorie_alg.proto          # gRPC 协议定义
├── alg/
│   └── libs/
│       ├── win/                    # Windows DLL
│       ├── linux_x86_64/           # Linux x86_64 SO
│       └── linux_aarch64/          # Linux ARM64 SO
└── python/
    ├── calorie_alg_wrapper.py      # ctypes 封装层
    ├── calorie_alg_pb2.py          # protobuf 生成
    ├── calorie_alg_pb2_grpc.py     # gRPC 生成
    ├── server.py                   # gRPC 服务端
    ├── client.py                   # 测试客户端
    └── requirements.txt            # Python 依赖
```

### 6.2 直接运行（Windows）

```powershell
cd calorie_alg_service\python
pip install -r requirements.txt
python server.py --host 0.0.0.0 --port 50051
```

### 6.3 直接运行（Linux）

```bash
cd calorie_alg_service/python
pip3 install -r requirements.txt
python3 server.py --host 0.0.0.0 --port 50051
```

### 6.4 Docker 部署

**Dockerfile**（位于项目根目录）：

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libstdc++6 libgcc-s1 libgomp1 && \
    rm -rf /var/lib/apt/lists/*

ARG ALG_ARCH=linux_x86_64

WORKDIR /app

COPY python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY python/ ./python/
COPY alg/libs/${ALG_ARCH}/ ./alg/libs/${ALG_ARCH}/

EXPOSE 50051

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import grpc; from grpc_health.v1 import health_pb2, health_pb2_grpc; \
    ch = grpc.insecure_channel('127.0.0.1:50051'); \
    stub = health_pb2_grpc.HealthStub(ch); \
    stub.Check(health_pb2.HealthCheckRequest(service='calorie_alg.CalorieAlgService'))" || exit 1

CMD ["python", "python/server.py", "--host", "0.0.0.0", "--port", "50051"]
```

**构建与运行：**

```bash
# x86_64
docker build -t calorie-alg-server:latest .
docker run -d -p 50051:50051 --name calorie-alg calorie-alg-server:latest

# ARM64
docker build --build-arg ALG_ARCH=linux_aarch64 -t calorie-alg-server:latest .
```

**Docker Compose：**

```yaml
services:
  calorie-alg:
    build:
      context: .
      args:
        ALG_ARCH: ${CALORIE_ALG_ARCH:-linux_x86_64}
    ports:
      - "50051:50051"
    restart: unless-stopped
```

### 6.5 服务端参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--host` | `0.0.0.0` | 监听地址 |
| `--port` | `50051` | 监听端口 |
| `--workers` | `10` | gRPC 线程池大小 |

---

## 七、错误处理

### 7.1 gRPC 状态码

服务端已集成 `_ExceptionInterceptor` 异常拦截器，所有异常统一转换为 gRPC 状态码：

| 场景 | gRPC StatusCode | 说明 |
|------|-----------------|------|
| 正常返回 | `OK` | 接口调用成功 |
| 原生库异常（OSError / access violation） | `INTERNAL` | 错误信息格式：`native lib error: <异常详情>` |
| 其他服务端异常 | `INTERNAL` | 错误信息格式：`server error: <异常类型>: <详情>` |

### 7.2 Java 客户端异常处理示例

```java
import io.grpc.StatusRuntimeException;

try {
    SleepInfoResponse resp = stub.getSleepInfo(
            UserRequest.newBuilder().setUsername("user001").build());
    // 正常处理
} catch (StatusRuntimeException e) {
    switch (e.getStatus().getCode()) {
        case INTERNAL:
            // 原生库或服务端异常，建议重试或记录日志
            log.error("算法服务异常: {}", e.getStatus().getDescription());
            break;
        case UNAVAILABLE:
            // 服务不可达，建议重试
            break;
        default:
            log.error("gRPC 调用失败: {}", e.getStatus());
    }
}
```

### 7.3 业务返回值约定

`IntResponse.value` 的业务返回值（非 gRPC 状态码）：

| 返回值 | 含义 |
|--------|------|
| `0` | 成功 |
| `-1` | 参数错误（如空用户名、空指针） |
| 其他负值 | 算法库内部异常 |

`SleepInfoResponse.ret`：
| 返回值 | 含义 |
|--------|------|
| `0` | 成功，`info` 字段有效 |
| 非 0 | 失败，`info` 字段无意义 |
