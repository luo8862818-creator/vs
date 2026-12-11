# -*- coding: utf-8 -*-
"""
V1.2.37 新增 床垫HRV/睡眠阶段 实时+历史接口 专项测试

需求来源(提测电子流 2026-11-05):
  - SOBM-188 接收设备HRV数据并能通过接口返回 (HRV值+质量, 兼容BCG嵌入式广播)
  - SOBM-189 接收设备实时睡眠阶段数据并能通过接口返回

调用方式: 统一走 core/api 封装的 vs_api 单例(VSAlgorithmApi),
          不再自行 cdll.LoadLibrary / 注册 argtypes, 与 business 层入口一致。

覆盖场景:
  1. VSAlgorithmApi 已封装 11 个新接口方法
  2. 实时HRV 写入-读回-质量回环 / 最近邻语义 / 越界拒绝不污染
  3. 实时睡眠阶段 写入-读回-最近邻 / 早于首条返回-1
  4. 实时通道与历史通道缓存相互隔离
  5. 历史HRV 回环 / 最近邻 / 越界拒绝 / 空查询(早于首条、ts=0)
  6. 历史睡眠阶段 回环 / 最近邻 / 早于首条返回-1
  7. 多用户写入隔离
  8. vsMattressClearHistoryDataAPI 清除后返回-1/-1.0

约定(摘自 V1.2.37_新增接口文档摘要):
  - ts: 毫秒级 Unix 时间戳
  - stage: 0=清醒 1=REM 2=浅睡 3=深睡
  - HRV 有效范围 [3,200] ms(SDNN), 越界写入返回 -255 且不写入缓存
  - 查询语义: 精确命中或返回 ts 之前最近一条; 无更早记录时 int 返回 -1, float 返回 -1.0
"""
import os
import sys

# 添加项目根目录到路径
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, PROJECT_ROOT)

from core.api import vs_api  # 统一入口, 与 conftest / business 层一致
from core.api.vs_dll_api import VSAlgorithmApi

# 毫秒时间戳基准, 与提测包自测脚本保持一致
T0 = 1786000000000
MAC = 'AA:BB:CC:DD:EE:FF'

# V1.2.37 新增接口方法清单(应已封装在 VSAlgorithmApi 上)
NEW_METHODS = [
    # 实时通道
    'vsMattressAddHrvAPI', 'vsMattressAddSleepStageAPI',
    'vsMattressGetHrvAPI', 'vsMattressGetHrvQualityAPI', 'vsMattressGetSleepStageAPI',
    # 历史通道
    'vsMattressAddHistoryHrvAPI', 'vsMattressAddHistorySleepStageAPI',
    'vsMattressGetHistoryHrvAPI', 'vsMattressGetHistoryHrvQualityAPI', 'vsMattressGetHistorySleepStageAPI',
    # 配套清除
    'vsMattressClearHistoryDataAPI',
]


def test_exports():
    """1. VSAlgorithmApi 已封装 11 个新接口方法(DLL 导出一致性由 audit_dll_vs_doc.py 保障)"""
    missing = [m for m in NEW_METHODS if not hasattr(VSAlgorithmApi, m)]
    assert not missing, f'VSAlgorithmApi 缺失方法: {missing}'


def test_realtime_hrv_loopback():
    """2. 实时HRV: 写入(50.5,q2)后读回值与质量一致"""
    u = 'v37_rt_hrv'
    r = vs_api.vsMattressAddHrvAPI(u, MAC, T0, 50.5, 2)
    assert r == 0, f'add hrv ret={r}'
    v = vs_api.vsMattressGetHrvAPI(u, T0)
    assert round(v, 2) == 50.5, f'get hrv={v}'
    q = vs_api.vsMattressGetHrvQualityAPI(u, T0)
    assert q == 2, f'get quality={q}'


def test_realtime_hrv_nearest():
    """3. 实时HRV: ts落在两点之间时取之前最近一条(含质量)"""
    u = 'v37_rt_near'
    vs_api.vsMattressAddHrvAPI(u, MAC, T0, 50.5, 2)
    vs_api.vsMattressAddHrvAPI(u, MAC, T0 + 60000, 66.25, 1)
    v = vs_api.vsMattressGetHrvAPI(u, T0 + 30000)
    assert round(v, 2) == 50.5, f'ts在两点之间 get={v}, 应取前一条50.5'
    q = vs_api.vsMattressGetHrvQualityAPI(u, T0 + 30000)
    assert q == 2, f'最近邻质量={q}, 应取前一条的2'
    assert round(vs_api.vsMattressGetHrvAPI(u, T0 + 60000), 2) == 66.25, '精确命中第二点'


def test_realtime_hrv_out_of_range():
    """4. 实时HRV: 越界(<3或>200)写入被拒绝且不污染缓存"""
    u = 'v37_rt_or'
    vs_api.vsMattressAddHrvAPI(u, MAC, T0, 50.0, 2)
    r_lo = vs_api.vsMattressAddHrvAPI(u, MAC, T0 + 60000, 2.0, 1)
    r_hi = vs_api.vsMattressAddHrvAPI(u, MAC, T0 + 120000, 250.0, 1)
    assert r_lo != 0, f'hrv=2(<3) 应被拒绝 ret={r_lo}'
    assert r_hi != 0, f'hrv=250(>200) 应被拒绝 ret={r_hi}'
    v = vs_api.vsMattressGetHrvAPI(u, T0 + 60000)
    assert round(v, 2) == 50.0, f'越界点未写入, get={v} 应仍为上一条50.0'


def test_realtime_sleep_stage():
    """5. 实时睡眠阶段: 依次写入0/1/2/3, 最近邻查询正确"""
    u = 'v37_rt_stage'
    for i, st in enumerate([0, 1, 2, 3]):
        r = vs_api.vsMattressAddSleepStageAPI(u, MAC, T0 + i * 60000, st)
        assert r == 0, f'add stage {st} ret={r}'
    assert vs_api.vsMattressGetSleepStageAPI(u, T0 + 120000) == 2, '精确命中 stage=2'
    assert vs_api.vsMattressGetSleepStageAPI(u, T0 + 150000) == 2, '最近邻取 stage=2'
    assert vs_api.vsMattressGetSleepStageAPI(u, T0 + 180000) == 3
    assert vs_api.vsMattressGetSleepStageAPI(u, T0 - 1000) == -1, '早于首条应返回-1'


def test_realtime_history_isolation():
    """6. 实时通道与历史通道缓存相互独立, 写入互不污染"""
    u = 'v37_iso'
    vs_api.vsMattressAddHrvAPI(u, MAC, T0, 50.5, 2)
    vs_api.vsMattressAddSleepStageAPI(u, MAC, T0, 2)
    # 实时写入后, 历史通道应为空
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0), 2) == -1.0, '实时写入后历史HRV应为-1.0'
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0) == -1, '实时写入后历史阶段应-1'
    # 反向: 历史写入后, 实时通道最近邻仍应取实时自己的点
    vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0 + 60000, 70.0, 3)
    v_rt = vs_api.vsMattressGetHrvAPI(u, T0 + 60000)
    assert round(v_rt, 2) == 50.5, f'历史写入不应污染实时通道, rt get={v_rt}'
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)


def test_history_hrv_loopback_and_edge():
    """7. 历史HRV: 回环/最近邻/越界/空查询(早于首条、ts=0)"""
    u = 'v37_hist_hrv'
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)
    r = vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0, 50.5, 2)
    assert r == 0
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0), 2) == 50.5, '精确命中HRV'
    assert vs_api.vsMattressGetHistoryHrvQualityAPI(u, T0) == 2, '质量回读'
    # 第二点(间隔60s)
    vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0 + 60000, 66.25, 1)
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0 + 30000), 2) == 50.5, '最近邻取前一条'
    assert vs_api.vsMattressGetHistoryHrvQualityAPI(u, T0 + 59000) == 2, '最近邻质量取前一条'
    # 越界写入被拒绝且不污染
    assert vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0 + 120000, 2.0, 1) != 0, 'hrv=2 应拒绝'
    assert vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0 + 180000, 250.0, 1) != 0, 'hrv=250 应拒绝'
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0 + 120000), 2) == 66.25, '越界点未写入, 仍取66.25'
    # 空查询
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0 - 1000), 2) == -1.0, '早于首条返回-1.0'
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, 0), 2) == -1.0, 'ts=0 返回-1.0'
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)


def test_history_sleep_stage():
    """8. 历史睡眠阶段: 回环/最近邻/早于首条返回-1"""
    u = 'v37_hist_stage'
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)
    for i, st in enumerate([0, 1, 2, 3]):
        assert vs_api.vsMattressAddHistorySleepStageAPI(u, MAC, T0 + i * 60000, st) == 0
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0 + 120000) == 2, '精确命中stage=2'
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0 + 150000) == 2, '最近邻取stage=2'
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0 + 180000) == 3
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0 - 1000) == -1, '早于首条返回-1'
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)


def test_multi_user_isolation():
    """9. 多用户写入互不干扰"""
    ua, ub = 'v37_usr_a', 'v37_usr_b'
    vs_api.vsMattressClearHistoryDataAPI(ua, T0 + 3600000)
    vs_api.vsMattressClearHistoryDataAPI(ub, T0 + 3600000)
    vs_api.vsMattressAddHistoryHrvAPI(ua, MAC, T0, 40.0, 1)
    vs_api.vsMattressAddHistoryHrvAPI(ub, MAC, T0, 90.0, 3)
    assert round(vs_api.vsMattressGetHistoryHrvAPI(ua, T0), 2) == 40.0, '用户A HRV'
    assert round(vs_api.vsMattressGetHistoryHrvAPI(ub, T0), 2) == 90.0, '用户B HRV'
    assert vs_api.vsMattressGetHistoryHrvQualityAPI(ua, T0) == 1, '用户A质量'
    assert vs_api.vsMattressGetHistoryHrvQualityAPI(ub, T0) == 3, '用户B质量'
    vs_api.vsMattressClearHistoryDataAPI(ua, T0 + 3600000)
    vs_api.vsMattressClearHistoryDataAPI(ub, T0 + 3600000)


def test_clear_history():
    """10. vsMattressClearHistoryDataAPI 清除后查询返回-1/-1.0"""
    u = 'v37_clr'
    vs_api.vsMattressAddHistoryHrvAPI(u, MAC, T0, 55.0, 2)
    vs_api.vsMattressAddHistorySleepStageAPI(u, MAC, T0, 3)
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0), 2) == 55.0, '清除前应有值'
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0) == 3
    vs_api.vsMattressClearHistoryDataAPI(u, T0 + 3600000)
    assert round(vs_api.vsMattressGetHistoryHrvAPI(u, T0), 2) == -1.0, '清除后HRV应-1.0'
    assert vs_api.vsMattressGetHistorySleepStageAPI(u, T0) == -1, '清除后阶段应-1'


if __name__ == '__main__':
    print('DLL:', vs_api.dll_path)
    test_exports()
    print('[1] VSAlgorithmApi 方法封装检查 PASS')
    test_realtime_hrv_loopback()
    print('[2] 实时HRV回环 PASS')
    test_realtime_hrv_nearest()
    print('[3] 实时HRV最近邻 PASS')
    test_realtime_hrv_out_of_range()
    print('[4] 实时HRV越界拒绝 PASS')
    test_realtime_sleep_stage()
    print('[5] 实时睡眠阶段 PASS')
    test_realtime_history_isolation()
    print('[6] 实时/历史通道隔离 PASS')
    test_history_hrv_loopback_and_edge()
    print('[7] 历史HRV回环与边界 PASS')
    test_history_sleep_stage()
    print('[8] 历史睡眠阶段 PASS')
    test_multi_user_isolation()
    print('[9] 多用户隔离 PASS')
    test_clear_history()
    print('[10] 历史缓存清除 PASS')
    print('\n==== V1.2.37 HRV/睡眠阶段专项用例全部通过 ====')
