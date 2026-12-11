import ctypes
from ctypes import cdll, c_int, c_float, c_uint32, c_ulonglong, POINTER

from core.model.sleep_stage import SleepStageInfo


class VSExtendedApi:
    """
    未文档化扩展接口封装层
    迁移自旧项目 StatusAlg 中、状态算法 DLL 实际导出但 PDF 接口文档未列出的接口。
    与 VSAlgorithmDll 共用同一个已加载的 DLL 句柄。
    """

    # 丢失睡眠阶段信息的最大缓存条数
    LOST_SLEEP_MAX = 10

    def __init__(self, dll):
        self.dll = dll

        # 15. 获取疲劳指数
        self.dll.vs_get_fatigue_index.argtypes = []
        self.dll.vs_get_fatigue_index.restype = c_int

        # 16. 获取压力指数
        self.dll.vs_get_pressure_index.argtypes = []
        self.dll.vs_get_pressure_index.restype = c_int

        # 17. 获取卡路里消耗
        self.dll.vs_get_calorie.argtypes = []
        self.dll.vs_get_calorie.restype = c_int

        # 18. 获取衣服穿着状态
        self.dll.vs_get_clothes_status.argtypes = []
        self.dll.vs_get_clothes_status.restype = c_int

        # 19. 获取睡眠阶段
        self.dll.vs_get_sleep_stage.restype = SleepStageInfo

        # 20. 浅睡眠标记（开始入睡）
        self.dll.vs_set_data_by_light_sleep.argtypes = [c_uint32, c_int]
        self.dll.vs_set_data_by_light_sleep.restype = c_int

        # 21. 深睡眠恢复标记
        self.dll.vs_set_data_by_deep_sleep.argtypes = [c_uint32, SleepStageInfo, c_int, c_int]
        self.dll.vs_set_data_by_deep_sleep.restype = c_int

        # 22. 获取丢失的睡眠阶段
        self.dll.vs_get_lost_sleep_info.argtypes = [POINTER(SleepStageInfo), c_int]
        self.dll.vs_get_lost_sleep_info.restype = c_int

        # 23. 设置睡眠参数（code 101~105）
        self.dll.vs_set_sleep_params.argtypes = [c_int, c_float]
        self.dll.vs_set_sleep_params.restype = c_int

        # 24. 计算两个打包时间戳的间隔
        self.dll.vs_get_time_gap.argtypes = [c_uint32, c_uint32]
        self.dll.vs_get_time_gap.restype = c_ulonglong

        # 25. 时间戳偏移更新
        self.dll.vs_update_ts.argtypes = [c_uint32, c_int]
        self.dll.vs_update_ts.restype = c_int

        # 26. 更新坐标轴变换矩阵
        self.dll.vs_update_transform_matrix.argtypes = [
            POINTER(POINTER(c_float)), c_int, c_int
        ]
        self.dll.vs_update_transform_matrix.restype = c_int

    # ------------------------------------------------------------------
    # 对外 Python 方法
    # ------------------------------------------------------------------

    def get_fatigue_index(self) -> int:
        """获取疲劳指数"""
        return self.dll.vs_get_fatigue_index()

    def get_pressure_index(self) -> int:
        """获取压力指数"""
        return self.dll.vs_get_pressure_index()

    def get_calorie(self) -> int:
        """获取卡路里消耗"""
        return self.dll.vs_get_calorie()

    def get_clothes_status(self) -> int:
        """获取衣服穿着状态"""
        return self.dll.vs_get_clothes_status()

    def get_sleep_stage(self) -> SleepStageInfo:
        """获取当前睡眠阶段结构体"""
        return self.dll.vs_get_sleep_stage()

    def set_data_by_light_sleep(self, ts: int, is_awake: int) -> int:
        """浅睡眠标记：传入打包时间戳与是否体动唤醒"""
        return self.dll.vs_set_data_by_light_sleep(c_uint32(ts), is_awake)

    def set_data_by_deep_sleep(self, ts: int, stage_info: SleepStageInfo,
                               status: int, is_awake: int) -> int:
        """深睡眠恢复标记"""
        return self.dll.vs_set_data_by_deep_sleep(c_uint32(ts), stage_info, status, is_awake)

    def get_lost_sleep_info(self, max_count: int = LOST_SLEEP_MAX):
        """获取丢失的睡眠阶段列表"""
        stage_array = (SleepStageInfo * max_count)()
        valid_num = self.dll.vs_get_lost_sleep_info(stage_array, max_count)
        return [stage_array[i] for i in range(valid_num)]

    def set_sleep_params(self, code: int, value: float) -> int:
        """设置睡眠参数，code 范围 101~105"""
        return self.dll.vs_set_sleep_params(code, c_float(value))

    def get_time_gap(self, start_ts: int, end_ts: int) -> int:
        """获取两个打包时间戳之间的间隔（秒）"""
        return self.dll.vs_get_time_gap(c_uint32(start_ts), c_uint32(end_ts))

    def update_ts(self, ts: int, skip_ts: int) -> int:
        """时间戳偏移更新，返回 ts + skip_ts"""
        return self.dll.vs_update_ts(c_uint32(ts), skip_ts)

    def update_transform_matrix(self, matrix, row: int, col: int) -> int:
        """
        更新坐标轴变换矩阵

        param: matrix 二维浮点序列（row 行 col 列） row 行数 col 列数
        """
        row_pointer_type = POINTER(c_float) * row
        array = row_pointer_type()
        for i in range(row):
            row_buf = (c_float * col)(*[float(v) for v in matrix[i]])
            array[i] = row_buf
        return self.dll.vs_update_transform_matrix(array, row, col)
