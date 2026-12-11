import os
import sys
import ctypes

import numpy as np
# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.api.dll_structs import PARAMS_MAP
from core.utils.heart_resp_util import HeartRespUtil
from core.model.workflow_result import WorkflowResult


class CompleteWorkflowBiz(Logger):
    def __init__(self, alg):
        super().__init__(log_file="logs/complete_workflow_biz.log", log_level="DEBUG", log_mode="verbose")
        self.alg = alg
        self.hr_rr_util = HeartRespUtil()
        
    def run_complete_workflow(self, file_path, device_type, sr):
        """
        运行完整的算法流程
        
        params:
            file_path: 输入数据文件路径
            device_type: 设备类型标识
            sr: 采样率
        Returns:
            心率数据、呼吸数据、信号质量、BCG状态、呼吸状态
        """
        # 读取输入数据
        self.log_info(f"开始获取呼吸数据，文件路径: {file_path}, 设备类型: {device_type}")
        
        heart_rate_data, respiration_rate_data, timestamp_data = self.hr_rr_util.get_data_for_resp(file_path)
        self.log_info(f"读取到 {len(heart_rate_data)} 条心率数据，{len(respiration_rate_data)} 条呼吸数据")
        
        if not heart_rate_data:
            self.log_error("呼吸数据中包含心率数据、呼吸数据、时间戳数据为空，无法计算")
            return [], [], []
        
        # 算法初始化
        try:
            version_info = "N/A"
            self.log_debug("初始化BCG算法库")
            ver_str, ret_code = self.alg.vs_getBcgVersionAPI()
            if ret_code == 0:
                version_info = ver_str
            else:
                version_info = f"err_code:{ret_code}" 
            
            self.log_debug("算法版本信息: " + version_info)

        # 设置设备类型参数
            self.log_debug(f"设置设备类型: {device_type}")
            self.alg.setBcgAlgDeviceTypeAPI(device_type)     
        
        # 设置算法参数
            self.log_debug(f"设置算法参数，共 {len(PARAMS_MAP)} 个参数")
            for code, val in PARAMS_MAP:
                self.alg.setBcgAlgParamsAPI(code, val)
                self.log_debug(f"设置参数 code={code}, val={val}")
        
        #  设置心率和呼吸增益
            self.alg.setHrAlgGainAPI(1)
            self.log_debug("设置心率增益为1")
            
            self.alg.setRespAlgGainAPI(1)
            self.log_debug("设置呼吸增益为1")
            
        # 逐帧注入数据并按采样率间隔获取算法计算结果
            self.log_debug("开始逐帧注入数据并获取呼吸计算结果")
            
            ts = []
            bcg_hr = []
            resp_rate = []
            bcg_quality = []
            bcg_hr_status = []
            bcg_hr_gears = []
            bcg_resp_status = []
            bcg_resp_gears= []
            
            for i in range(len(heart_rate_data)):
                self.alg.setHeartRateDataAPI(heart_rate_data[i])
                try:
                    self.alg.setRawBcgData(heart_rate_data[i])
                except AttributeError:
                    pass  # 部分旧版DLL无setRawBcgData接口, 兼容跳过
                self.alg.setRespRateDataAPI(respiration_rate_data[i])      
                if i % sr == 0:
                    ts.append(timestamp_data[i])
                    bcg_hr.append(self.alg.getHearRateAPI())
                    resp_rate.append(self.alg.getRespRateAPI())
                    bcg_quality.append(self.alg.getBcgQualityAPI())
                    bcg_hr_status.append(self.alg.getBcgStatusAPI())
                    bcg_hr_gears.append(self.alg.getHrAlgGainAPI())
                    bcg_resp_status.append(self.alg.getRespStatusAPI())
                    bcg_resp_gears.append(self.alg.getRespAlgGainAPI())
                    
            self.log_info(f"完成数据注入，共获得 {len(ts)} 个数据点")
        
        # 获取设备类型参数
            device_type_info = self.alg.getBcgAlgDeviceTypeAPI()          
            workflow_result = WorkflowResult(
            version_info=version_info,
            device_type_info=device_type_info,
            ts=ts,
            bcg_hr=bcg_hr,
            resp_rate=resp_rate,
            bcg_quality=bcg_quality,
            bcg_hr_status=bcg_hr_status,
            bcg_hr_gears=bcg_hr_gears,
            bcg_resp_status=bcg_resp_status,
            bcg_resp_gears=bcg_resp_gears
        )
        # 返回心率数据、呼吸数据、信号质量、BCG状态、呼吸状态
        except Exception as e:
            self.log_error(f"算法调用异常: {e}")
            raise
        return workflow_result