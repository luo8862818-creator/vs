# 单接口边界 / 契约用例迁移对照

迁移来源：旧项目 `E:\work\clothes_rebuild\tests\api\test_vs_*.py`（23 个用例文件）
落地位置：新项目 `tests/test_dll/test_interface_boundary.py`（裸 DLL 契约层）
业务结果断言：`tests/test_business/*.yaml`（真实数据驱动，不在本目录重复）

## 一、已迁移到本目录的单接口契约用例

| 旧用例 | 接口 | 新用例分组 | 校验内容 |
| --- | --- | --- | --- |
| test_vs_get_version_01 | vs_get_version | TestGetVersionContract | 返回码 0、非空字符串、版本格式、多次一致、缓冲区长度边界 |
| test_vs_init_alg_02 | vs_init_alg | TestInitAlgContract | 正常初始化、重复初始化、无效 DLL 路径抛 OSError |
| test_vs_send_data_03 | vs_send_data | TestSendDataContract | 返回值 ∈{0,1}、三轴量程边界、极端整数不崩溃、返回类型 |
| test_vs_set_sample_rate_05 | vs_set_sample_rate | TestSetSampleRateContract | 范围内 0、范围外 -1；采样率范围 [5,15]（PDF 1.2.7） |
| test_vs_set_temp_12 | vs_set_temp | TestSetTempContract | 范围内 0、下限外 <0；范围 [0,45.5]（旧 config，PDF 未给数值范围） |
| test_vs_set_humi_13 | vs_set_humi | TestSetHumiContract | 范围内 0、上下限外 <0；范围 [0,100]（旧 config） |
| （PDF 1.2.13） | vs_set_level | TestSetLevelContract | void 接口，范围内/外仅校验不崩溃（无返回码可断言） |
| test_vs_get_time_gap_21 | vs_get_time_gap | TestTimestampContract | 相等/正间隔/逆序/跨月/跨年，打包时间戳域算术精确 |
| test_vs_update_ts_22 | vs_update_ts | TestTimestampContract | 打包域偏移 ±秒，解包后等于原 Unix 时间 + skip；含无符号掩码处理 |
| （工具层） | TimestampUtil | TestTimestampContract | 打包/解包往返一致 |
| test_vs_set_sleep_params_23 | vs_set_sleep_params | TestSetSleepParamsContract | code 101~105 成功、无效 code 失败、负值失败、重复调用 |
| test_vs_set_data_by_light_sleep_18 | vs_set_data_by_light_sleep | TestLightSleepContract | 合法/非法时间戳、awake 取值不崩溃且返回整数（DLL 未做入参校验） |
| test_vs_set_by_deep_sleep_19 | vs_set_data_by_deep_sleep | TestDeepSleepContract | 合法结构体调用不崩溃、返回整数 |
| test_vs_get_lost_sleep_info_20 | vs_get_lost_sleep_info | TestLostSleepInfoContract | 返回 list、长度 0~10、stage 0~3、stop≥start≥0、多次调用 |

## 二、未迁移及原因

| 旧用例 | 处置 | 原因 / 新项目对应覆盖 |
| --- | --- | --- |
| test_vs_get_status_04 | 不迁移 | 旧为纯 mock；真实结果由 YAML `get_status` 覆盖 |
| test_vs_get_lie_status_06 | 不迁移 | 纯 mock；YAML `get_lie_status` |
| test_vs_get_sleep_ture_over_times_07 | 已覆盖 | 冒烟 + YAML `get_turnover_times` |
| test_vs_get_steps_08 | 不迁移 | 纯 mock；YAML `get_steps` |
| test_vs_get_step_intensity_09 | 不迁移 | 纯 mock；YAML `get_intensity` |
| test_vs_get_step_realtime_intensity_10 | 不迁移 | 纯 mock；YAML `get_realtime_intensity` |
| test_vs_get_clothes_status_11 | 已覆盖 | 冒烟 + YAML `get_clothes_status` |
| test_vs_set_fatigue_index_14 | 不迁移 | 纯 mock；YAML `get_fatigue_index_list` |
| test_vs_get_pressure_index_15 | 不迁移 | 纯 mock；YAML `get_pressure_index_list` |
| test_vs_get_calorie_16 | 已覆盖 | 冒烟 + YAML `get_calorie` |
| test_vs_get_sleep_stage_17 | 不迁移 | 纯 mock；YAML `get_sleep_stages` |

## 三、实测确认的 DLL 缺陷（xfail，strict=False）

严格按文档契约断言时，以下边界 v1.2.24 当前未强制，用例以 xfail 记录，DLL 修复后会转为 xpass：

1. **温度上限未强制**：>45.5（45.6 / 46.0 / 100.0）仍返回 0，文档要求范围外 <0。
2. **采样率下限未强制**：<5（4.9 / 1.0 / 2.0 / 0.1）仍返回 0，文档要求 -1；上限 15 已强制。
3. **睡眠参数值上限未强制**：>65535（65535.1 / 70000.0）仍返回 0；code 与负值已强制。

## 四、明确不迁移的脆弱 / 需求不明项

- 版本号小缓冲区 / 空指针：存在越界写崩溃风险，旧用例本身多为 skip。
- send_data 的 None / 浮点入参：ctypes 层直接抛 ArgumentError，封装不做类型兜底，非 DLL 契约。
- 线程安全、多实例、未初始化行为断言：依赖不确定内部状态。
- FPS / CPS 性能阈值：旧用例不稳定，且属性能专项而非接口契约。

## 五、运行方式

```powershell
# 仅跑裸 DLL 契约用例
python -m pytest tests/test_dll/test_interface_boundary.py -q

# 整个裸 DLL 目录（含既有冒烟与文档导出审计）
python -m pytest tests/test_dll -q
```
