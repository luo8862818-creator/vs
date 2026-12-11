import pathlib
import re
from typing import List, Tuple

from .logger import Logger


class DocOperator(Logger):
    """
    文件操作工具类：
    提供加速度数据文件的解析、
    文件信息提取、
    目录操作等功能、
    解析文件夹名称，提取运动状态和采样率信息
    """
    def __init__(self):
        super().__init__(log_file="logs/doc_operator.log", log_level="DEBUG")
        self.log_info("DocOperator initialized")
    
    def parse_file_content(self, filepath: str) -> List[Tuple[int, int, int]]:
        """
        解析加速度数据文件
        支持：空格/逗号分隔 | int/float → 统一转 int(x10)
        严格校验：非空、3轴、可转数字
        
        param:  filepath: 加速度数据文件路径
        return: 解析后的加速度数据列表，格式为 [(x1, y1, z1), (x2, y2, z2), ...]
        """
        try:
            lines = pathlib.Path(filepath).read_text().splitlines()
        except OSError as e:
            raise RuntimeError(f"文件读取失败: {e}") from e
        
        # 海象运算符：先过滤空行再检查是否有内容
        # 先赋值，再判断一行完成 “清洗数据 + 判断为空”
        if not(lines := [line.strip() for line in lines if line.strip()]):
            raise ValueError("文件内容不能为空")
        
        data = []
        for line_num, line in enumerate(lines, 1):
            parts = re.split(r'[,\s]+', line)
            
            if len(parts) != 3:
                raise ValueError(f"第 {line_num} 行格式错误: 期望3个值，实际 {len(parts)} 个")
            
            try:
                x, y, z = (float(v) * 10 for v in parts)
                data.append((int(x), int(y), int(z)))

            except ValueError as e:
                raise ValueError(f"第 {line_num} 行数值转换错误: {e}") from e

        return data

    def parse_env_file(self, filepath: str, category: str = "temperature") -> List[float]:
        """
        解析环境量序列文件（单列：温度/湿度）
        支持：空行、# 注释行；温度转 float，湿度转 int

        param: filepath 文件路径  category temperature/humidity
        return: 环境值列表
        """
        try:
            lines = pathlib.Path(filepath).read_text().splitlines()
        except OSError as e:
            raise RuntimeError(f"文件读取失败: {e}") from e

        data = []
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            try:
                if category == "humidity":
                    data.append(int(float(line)))
                else:
                    data.append(float(line))
            except ValueError as e:
                raise ValueError(f"第 {line_num} 行环境值转换错误: {e}") from e

        if not data:
            raise ValueError("环境数据文件内容不能为空")
        return data

    def parse_ts_file(self, filepath: str) -> List[int]:
        """
        解析时间戳文件（格式：毫秒时间戳,序号），返回毫秒时间戳列表
        """
        try:
            lines = pathlib.Path(filepath).read_text().splitlines()
        except OSError as e:
            raise RuntimeError(f"文件读取失败: {e}") from e

        ts_list = []
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            parts = re.split(r'[,\s]+', line)
            try:
                ts_list.append(int(float(parts[0])))
            except ValueError as e:
                raise ValueError(f"第 {line_num} 行时间戳转换错误: {e}") from e

        if not ts_list:
            raise ValueError("时间戳文件内容不能为空")
        return ts_list
