import ctypes
from ctypes import cdll, c_char, c_int, c_float
import os
import sys

# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.api.vs_extended_api import VSExtendedApi
from core.business.posture_recognize_biz import PostureRecognizeBusiness
from core.business.turnover_detection_biz import TurnoverDetectionBusiness
from core.business.sport_intensity_biz import SportIntensityBusiness
from core.business.sport_step_biz import SportStepBusiness
from core.business.fatigue_index_biz import FatigueIndexBusiness
from core.business.pressure_index_biz import PressureIndexBusiness
from core.business.sleep_stage_biz import SleepStageBusiness
from core.business.calorie_biz import CalorieBusiness


class VSAlgorithmDll:
    """
    服装算法 DLL 接口封装层
    对应你的架构：接口类（dll → ctypes → Python）
    """

    def __init__(self, dll_path: str = r"./libs/libstatus_alg_v1.2.24.dll"):
        # 加载DLL
        self.dll = cdll.LoadLibrary(dll_path)

        # ------------------------------
        # 1. 获取版本号
        # ------------------------------
        self.dll.vs_get_version.argtypes = [ctypes.POINTER(c_char), c_int]
        self.dll.vs_get_version.restype = c_int

        # ------------------------------
        # 2. 初始化算法
        # ------------------------------
        self.dll.vs_init_alg.argtypes = []
        self.dll.vs_init_alg.restype = None

        # ------------------------------
        # 3. 添加加速度数据
        # ------------------------------
        self.dll.vs_send_data.argtypes = [c_int, c_int, c_int]
        self.dll.vs_send_data.restype = c_int

        # ------------------------------
        # 4. 传入温度
        # ------------------------------
        self.dll.vs_set_temp.argtypes = [c_float]
        self.dll.vs_set_temp.restype = c_int

        # ------------------------------
        # 5. 传入湿度
        # ------------------------------
        self.dll.vs_set_humi.argtypes = [c_int]
        self.dll.vs_set_humi.restype = c_int

        # ------------------------------
        # 6. 获取运动状态
        # ------------------------------
        self.dll.vs_get_status.argtypes = []
        self.dll.vs_get_status.restype = c_int

        # ------------------------------
        # 7. 设置采样率
        # ------------------------------
        self.dll.vs_set_sample_rate.argtypes = [c_float]
        self.dll.vs_set_sample_rate.restype = c_int

        # ------------------------------
        # 8. 获取躺姿
        # ------------------------------
        self.dll.vs_get_lie_status.argtypes = []
        self.dll.vs_get_lie_status.restype = c_int

        # ------------------------------
        # 9. 获取翻身次数（调用后清零）
        # ------------------------------
        self.dll.vs_get_sleep_turn_over_times.argtypes = []
        self.dll.vs_get_sleep_turn_over_times.restype = c_int

        # ------------------------------
        # 10. 获取运动量（步数，调用后清零）
        # ------------------------------
        self.dll.vs_get_steps.argtypes = []
        self.dll.vs_get_steps.restype = c_int

        # ------------------------------
        # 11. 获取运动强度（调用后清零）
        # ------------------------------
        self.dll.vs_get_step_intensity.argtypes = []
        self.dll.vs_get_step_intensity.restype = c_int

        # ------------------------------
        # 12. 获取实时运动强度（10秒均值）
        # ------------------------------
        self.dll.vs_get_step_realtime_intensity.argtypes = []
        self.dll.vs_get_step_realtime_intensity.restype = c_int

        # ------------------------------
        # 13. 设置跌倒灵敏度（0-10,默认5）
        # ------------------------------
        self.dll.vs_set_level.argtypes = [c_int]
        self.dll.vs_set_level.restype = None

        # ------------------------------
        # 14. 获取跌倒时的冲击力
        # ------------------------------
        self.dll.vs_get_fall_impact_force.argtypes = []
        self.dll.vs_get_fall_impact_force.restype = c_int
        
        
        # 未文档化扩展接口封装（疲劳/压力/卡路里/睡眠阶段等）
        self.extended = VSExtendedApi(self.dll)

        self.use_dll_process_intensity = SportIntensityBusiness(self)
        self.use_dll_process_step = SportStepBusiness(self)
        self.use_dll_process_turnover = TurnoverDetectionBusiness(self)
        self.use_dll_process_posture = PostureRecognizeBusiness(self)
        self.use_dll_process_fatigue = FatigueIndexBusiness(self)
        self.use_dll_process_pressure = PressureIndexBusiness(self)
        self.use_dll_process_sleep_stage = SleepStageBusiness(self)
        self.use_dll_process_calorie = CalorieBusiness(self)

    # -------------------------------------------------------------------------
    # 下面是对外提供的 Python 方法，业务类直接调用
    # -------------------------------------------------------------------------

    def get_version(self) -> str:
        """获取算法版本号"""
        version = (c_char * 100)()
        ret = self.dll.vs_get_version(version, 100)
        return ret, version.value.decode('utf-8')

    def init_alg(self) -> None:
        """初始化算法"""
        self.dll.vs_init_alg()

    def send_data(self, acc_x: int, acc_y: int, acc_z: int) -> int:
        """
        传入三轴加速度（单位 10 倍 mg）
        返回：1=完成一次状态识别 0=未识别
        """
        return self.dll.vs_send_data(acc_x, acc_y, acc_z)

    def set_temp(self, temp: float) -> int:
        """
        传入温度
        返回：0=成功 <0=失败
        """
        return self.dll.vs_set_temp(c_float(temp))

    def set_humi(self, humi: int) -> int:
        """
        传入湿度
        返回：0=成功 <0=失败
        """
        return self.dll.vs_set_humi(humi)

    def get_status(self) -> int:
        """
        获取运动状态
        0=安静 1=走路 2=跑步 3=躺下 4=跌倒 5=未知状态 6=疑似跌倒 7=倒立
        """
        return self.dll.vs_get_status()

    def set_sample_rate(self, sr: float) -> bool:
        """设置采样率 5~15，返回是否成功（-1=失败 0=成功）"""
        ret = self.dll.vs_set_sample_rate(c_float(sr))
        return ret == 0

    def get_lie_status(self) -> int:
        """
        获取躺姿（需先get_status=3）
        0=不是躺下状态 1=平躺 2=趴着 3=左侧身 4=右侧身
        """
        return self.dll.vs_get_lie_status()

    def get_turnover_times(self) -> int:
        """获取翻身次数（获取后自动清零）"""
        return self.dll.vs_get_sleep_turn_over_times()

    def get_steps(self) -> int:
        """获取运动量/步数（获取后自动清零）"""
        return self.dll.vs_get_steps()

    def get_intensity(self) -> int:
        """获取运动强度（获取后自动清零）"""
        return self.dll.vs_get_step_intensity()

    def get_realtime_intensity(self) -> int:
        """获取实时运动强度（10秒平均），<0表示无效值"""
        return self.dll.vs_get_step_realtime_intensity()
    
    def set_level(self, level: int) -> None:
        """设置跌倒灵敏度（0-10,默认5）"""
        self.dll.vs_set_level(c_int(level)) 

    def get_fall_impact_force(self) -> int:
        """获取检测到跌倒时的冲击力"""
        return self.dll.vs_get_fall_impact_force()

if __name__ == "__main__":
    # 测试
    alg = VSAlgorithmDll()

    