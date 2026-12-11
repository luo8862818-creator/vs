import yaml
from typing import Any, Dict, List, Optional, Tuple

class ConfigLoader:
    """
    配置文件加载工具类
    用于加载和管理YAML格式的配置文件
    
    功能：
    - 从指定路径加载YAML配置文件
    - 提供获取单个配置项和全部配置的方法
    - 内置常用配置项的属性访问方式
    - 自动处理文件不存在和格式错误的情况
    """
    
    def __init__(self, config_path: str = 'config.yaml'):
        """
        初始化配置加载器
        
        参数：
        :param config_path: str - 配置文件的路径，默认为当前目录下的'config.yaml'
        """
        self.config_path = config_path
        self._config = None
        self.load_config()
    
    def load_config(self) -> None:
        """加载并解析YAML配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self._config = yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"配置文件 {self.config_path} 未找到")
        except yaml.YAMLError as e:
            raise ValueError(f"配置文件解析错误: {str(e)}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取指定键的配置值"""
        if self._config is None:
            self.load_config()
        return self._config.get(key, default)
    
    def get_all(self) -> Dict[str, Any]:
        """获取全部配置内容的副本"""
        if self._config is None:
            self.load_config()
        return self._config.copy()

    # ==================== 通用参数配置 ====================
    @property
    def TEMP_DIR(self) -> str:
        """临时文件目录路径"""
        return self.get('TEMP_DIR')
    
    @property
    def REPORT_DIR(self) -> str:
        """报告输出目录路径"""
        return self.get('REPORT_DIR')
    
    @property
    def SOURCE_DIR(self) -> str:
        """原始数据目录路径"""
        return self.get('SOURCE_DIR')
    
    @property
    def TARGET_DIR(self) -> str:
        """目标数据目录路径"""
        return self.get('TARGET_DIR')
    
    @property
    def FUSION_DLL(self) -> str:
        """测试动态链接库文件路径"""
        return self.get('FUSION_DLL')
    
    @property
    def HR_DLL(self) -> str:
        """心率呼吸算法动态链接库文件路径"""
        return self.get('HR_DLL')
    
    @property
    def TABLE_PATH(self) -> str:
        """算法参数表路径"""
        return self.get('TABLE_PATH')

    
    # ==================== 用例数据集配置 ==========
    @property
    def TEST_DATA_FILE(self) -> str:
        """用例数据集文件路径"""

    