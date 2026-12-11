"""
工作流结果处理工具模块
提供工作流结果计算和绘图等工具函数和工具类
"""
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

from core.utils.logger import Logger
from core.model.workflow_result import WorkflowResult


class WorkflowUtil(Logger):
    def __init__(self, workflow_result: WorkflowResult, log_file: str = "logs/workflow_util.log", log_level: str = "INFO", log_mode: str = "simple"):
        super().__init__(log_file=log_file, log_level=log_level, log_mode=log_mode)
        self.workflow_result = workflow_result
        
    def assert_workflow_result(self):
        """
        断言工作流结果是否符合预期
        
        Returns:
            tuple: (is_pass, msg) - (是否通过, 错误信息)
        """
        if self.workflow_result is None:
            return False, "工作流结果为空"

        # 修复：not 代表为空/None时触发失败
        if not self.workflow_result.version_info:
            return False, "工作流结果中版本信息为空"

        if self.workflow_result.device_type_info is None:
            return False, "工作流结果中设备类型信息为空"
        
        result = self.workflow_result
        data_fields = [
            ('时间戳', result.ts),
            ('心率', result.bcg_hr),
            ('呼吸率', result.resp_rate),
            ('信号质量', result.bcg_quality),
            ('心率状态', result.bcg_hr_status),
            ('心率档位', result.bcg_hr_gears),
            ('呼吸状态', result.bcg_resp_status),
            ('呼吸档位', result.bcg_resp_gears),
        ]
        
        for field_name, field_value in data_fields:
            if field_value is None or len(field_value) == 0:
                return False, f"工作流结果中 {field_name} 为空"
        
        field_lengths = [len(f[1]) for f in data_fields]
        if len(set(field_lengths)) != 1:
            length_info = ", ".join([f"{f[0]}:{len(f[1])}" for f in data_fields])
            return False, f"工作流结果各字段项数不一致: {length_info}"
        
        return True, None
        
