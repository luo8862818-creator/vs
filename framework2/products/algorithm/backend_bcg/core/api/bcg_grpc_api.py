# -*- coding: utf-8 -*-
"""BCG gRPC 接口封装层（对标原项目 core/api/vs_dll_api.py 的角色）。

职责：只做 gRPC channel/stub 的建立与 12 个 RPC 的极薄透传。
- 不做业务校验、不吞异常、不记业务日志；
- 参数校验与流程固化在 business 层，结果友好封装在 model 层；
- pb2/pb2_grpc 由被测服务发布目录提供，路径用环境变量 BCG_RELEASE_DIR 覆盖。

被测 RPC（protos/bcg_hrv.proto，V1.0.1）：
    AnalyzeSegment / SetFs / PushWave / GetHrvResult /
    SetMetrics / GetRespiration / GetState / GetHypertension /
    PushRawData / GetVersion / SetParams / GetParams
"""
import os
import sys

import grpc

# 被测服务发布目录（含 bcg_hrv_pb2 / bcg_hrv_pb2_grpc），默认取项目内
# releases/v1.0.1/，可用环境变量 BCG_RELEASE_DIR 覆盖（如切到 v1.0.0 回归）
_DEFAULT_RELEASE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "releases", "v1.0.1")
RELEASE_DIR = os.environ.get("BCG_RELEASE_DIR", _DEFAULT_RELEASE)
if RELEASE_DIR not in sys.path:
    sys.path.insert(0, RELEASE_DIR)

import bcg_hrv_pb2 as pb            # noqa: E402
import bcg_hrv_pb2_grpc as pbg     # noqa: E402


class BcgGrpcApi:
    """gRPC client 门面：懒加载 channel/stub，方法极薄透传。"""

    def __init__(self, addr: str = "127.0.0.1:50051", timeout: float = 10.0):
        self.addr = addr
        self.timeout = timeout
        self._channel = None
        self._stub = None
        # 业务实例挂载（对标 vs_dll_api.py 的 self.use_xxx 聚合根）
        from core.business.bcg_biz import BcgBusiness
        self.use_bcg = BcgBusiness(self)

    # ---------- 懒加载 ----------
    @property
    def stub(self):
        if self._stub is None:
            self._channel = grpc.insecure_channel(
                self.addr,
                options=[
                    ("grpc.max_receive_message_length", 128 * 1024 * 1024),
                    ("grpc.max_send_message_length", 128 * 1024 * 1024),
                ],
            )
            grpc.channel_ready_future(self._channel).result(timeout=self.timeout)
            self._stub = pbg.BcgHrvStub(self._channel)
        return self._stub

    # ---------- 12 个 RPC 极薄透传 ----------
    def get_version(self):
        return self.stub.GetVersion(pb.VersionRequest(), timeout=self.timeout)

    def set_fs(self, user_id: str, fs: float):
        return self.stub.SetFs(pb.SetFsRequest(user_id=user_id, fs=fs),
                               timeout=self.timeout)

    def push_wave(self, user_id: str, samples):
        return self.stub.PushWave(
            pb.PushWaveRequest(user_id=user_id, samples=samples),
            timeout=self.timeout)

    def get_hrv_result(self, user_id: str):
        return self.stub.GetHrvResult(pb.UserRequest(user_id=user_id),
                                      timeout=self.timeout)

    def set_metrics(self, user_id: str, hr: int, resp: int, state: int):
        return self.stub.SetMetrics(
            pb.MetricsRequest(user_id=user_id, hr=hr, resp=resp, state=state),
            timeout=self.timeout)

    def get_respiration(self, user_id: str):
        return self.stub.GetRespiration(pb.UserRequest(user_id=user_id),
                                       timeout=self.timeout)

    def get_state(self, user_id: str):
        return self.stub.GetState(pb.UserRequest(user_id=user_id),
                                  timeout=self.timeout)

    def get_hypertension(self, user_id: str):
        """V1.0.1 新增：读该 user_id 最新一次 0x06 包里的收缩压 SBP。"""
        return self.stub.GetHypertension(pb.UserRequest(user_id=user_id),
                                        timeout=self.timeout)

    def push_raw_data(self, user_id: str, data: str):
        return self.stub.PushRawData(
            pb.RawDataRequest(user_id=user_id, data=data),
            timeout=self.timeout)

    def analyze_segment(self, samples, fs: float, with_freq: bool = False):
        return self.stub.AnalyzeSegment(
            pb.SegmentRequest(samples=samples, fs=fs, with_freq=with_freq),
            timeout=self.timeout)

    def set_params(self, **kwargs):
        """V1.0.1 新增：设置全局算法门控参数（optional 字段，未传即不改）。

        kwargs 键名对齐 proto ParamsRequest：motion_frac_thr / consist_gate /
        ok_mark_max_frac / use_dense_span / window_s / update_s /
        window_5m_s / update_5m_s。
        """
        req = pb.ParamsRequest()
        for k, v in kwargs.items():
            setattr(req, k, v)
        return self.stub.SetParams(req, timeout=self.timeout)

    def get_params(self):
        """V1.0.1 新增：查询当前全局算法门控参数。"""
        return self.stub.GetParams(pb.ParamsRequest(), timeout=self.timeout)


# 模块级单例（对标 core/api/__init__.py 的 vs_api 懒加载门面）
_api = None


def get_bcg_api(addr: str = "127.0.0.1:50051") -> BcgGrpcApi:
    global _api
    if _api is None:
        _api = BcgGrpcApi(addr=addr)
    return _api
