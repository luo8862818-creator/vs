import os
import time
import types
from datetime import datetime
from typing import Optional


class GlobalLogConfig:
    """
    全局日志配置类
    
    设计思想：最常用的是默认模式，特殊情况做成可配置的
    
    默认配置（最常用）：
    - log_level: 'INFO' - 生产环境标准级别
    - log_mode: 'simple' - 简洁输出，减少噪音
    - auto_log_enabled: True - 默认启用自动日志
    - enable_logging: True - 默认启用日志
    
    可配置项：
    - 通过属性设置自定义配置
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._log_level = 'INFO'
            cls._instance._log_mode = 'verbose'
            cls._instance._auto_log_enabled = True
            cls._instance._enable_logging = True
        return cls._instance
    
    @property
    def log_level(self):
        return self._log_level
    
    @log_level.setter
    def log_level(self, level):
        if isinstance(level, str):
            if level in ['DEBUG', 'INFO', 'WARNING', 'ERROR']:
                self._log_level = level
        elif isinstance(level, (list, tuple)):
            valid_levels = [l for l in level if l in ['DEBUG', 'INFO', 'WARNING', 'ERROR']]
            if valid_levels:
                self._log_level = list(valid_levels)
    
    @property
    def log_mode(self):
        return self._log_mode
    
    @log_mode.setter
    def log_mode(self, mode):
        if mode in ['simple', 'verbose']:
            self._log_mode = mode
    
    @property
    def auto_log_enabled(self):
        return self._auto_log_enabled
    
    @auto_log_enabled.setter
    def auto_log_enabled(self, enabled):
        self._auto_log_enabled = bool(enabled)
    
    @property
    def enable_logging(self):
        return self._enable_logging
    
    @enable_logging.setter
    def enable_logging(self, enabled):
        self._enable_logging = bool(enabled)


class AutoLog:
    """
    自动日志装饰器基类
    
    使用 __getattribute__ 拦截方法调用，自动记录：
    - 方法调用信息（参数）
    - 方法返回值
    - 方法执行时间
    
    排除的方法（不自动记录）：
    - 以 __ 开头的魔法方法
    - 以 _ 开头的私有方法
    - 日志相关方法（log_*）
    """
    
    def __getattribute__(self, name):
        attr = object.__getattribute__(self, name)
        
        if isinstance(attr, types.MethodType):
            is_magic = name.startswith('__') and name.endswith('__')
            is_private = name.startswith('_')
            is_log_method = name.startswith('log_')
            
            if not (is_magic or is_private or is_log_method):
                return self._create_log_wrapper(name, attr)
        
        return attr
    
    def _create_log_wrapper(self, method_name, func):
        """创建带自动日志的包装函数"""
        def wrapper(*args, **kwargs):
            global_config = GlobalLogConfig()
            
            if not global_config.auto_log_enabled or not global_config.enable_logging:
                return func(*args, **kwargs)
            
            log_info = object.__getattribute__(self, 'log_info')
            log_debug = object.__getattribute__(self, 'log_debug')
            log_error = object.__getattribute__(self, 'log_error')
            
            start = time.time()
            try:
                if global_config.log_mode == 'verbose':
                    args_repr = [repr(arg) for arg in args[1:]] if args else []
                    kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
                    params = ', '.join(args_repr + kwargs_repr)
                    log_info(f"[自动日志] 调用: {method_name}({params})")
                    # attach 到 Allure
                    try:
                        import allure
                        allure.attach(f"方法: {method_name}\n参数: {params}",
                                      name=f"调用: {method_name}",
                                      attachment_type=allure.attachment_type.TEXT)
                    except Exception:
                        pass

                result = func(*args, **kwargs)
                duration = time.time() - start

                if global_config.log_mode == 'verbose':
                    result_repr = repr(result) if isinstance(result, (int, float, str, bool, type(None))) else f"<{type(result).__name__}>"
                    if isinstance(result, (list, tuple, dict)):
                        result_repr = repr(result)[:100] + "..." if len(repr(result)) > 100 else repr(result)
                    log_info(f"[自动日志] 返回: {method_name} -> {result_repr} (耗时: {duration:.4f}秒)")
                    # attach 到 Allure
                    try:
                        import allure
                        allure.attach(f"方法: {method_name}\n返回值: {result_repr}\n耗时: {duration:.4f}秒",
                                      name=f"返回: {method_name}",
                                      attachment_type=allure.attachment_type.TEXT)
                    except Exception:
                        pass
                else:
                    log_debug(f"[自动日志] {method_name} 执行完成 (耗时: {duration:.4f}秒)")

                return result
            except Exception as e:
                duration = time.time() - start
                log_error(f"[自动日志] 异常: {method_name} -> {type(e).__name__}: {e} (耗时: {duration:.4f}秒)")
                raise
        
        return wrapper


class Logger(AutoLog):
    """
    日志打印保存工具类（同时集成 Allure 报告）
    
    设计思想：最常用的是默认模式，其余少用或个例做成可配置的
    
    默认模式（最常用，开箱即用）：
    - log_level: 'INFO' - 打印 INFO/WARNING/ERROR
    - log_mode: 'simple' - 简洁输出格式
    - log_file: 默认生成，基于类名自动创建日志文件（如 logs/SleepBusiness.log）
    
    可配置项（少用或个例，按需配置）：
    - log_level: 可设置为 'DEBUG'/'WARNING'/'ERROR' 或自定义列表
    - log_mode: 可设置为 'verbose' 详细模式
    - log_file: 可指定自定义日志文件路径
    - enable_file_log: 可设置为 False 禁用日志文件（特殊需求）
    
    使用示例：
        # 默认模式（最常用）- 自动生成日志文件
        logger = Logger()
        
        # 自定义日志文件
        logger = Logger(log_file="logs/custom.log")
        
        # 禁用日志文件（特殊需求）
        logger = Logger(enable_file_log=False)
        
        # 详细调试模式（少用）
        logger = Logger(log_level="DEBUG", log_mode="verbose")
        
        # 全局配置（影响所有日志器）
        GlobalLogConfig().log_level = 'DEBUG'
        GlobalLogConfig().enable_logging = False
    """
    
    LOG_LEVELS = {
        'DEBUG': 0,
        'INFO': 1,
        'WARNING': 2,
        'ERROR': 3
    }
    
    def __init__(self, log_file: Optional[str] = None, log_level=None, log_mode: str = None, enable_file_log: bool = True):
        self._enable_file_log = enable_file_log
        
        if enable_file_log:
            if log_file:
                self.log_file = log_file
            else:
                class_name = self.__class__.__name__
                self.log_file = f"logs/{class_name}.log"
            
            log_dir = os.path.dirname(self.log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir)
        else:
            self.log_file = None
        
        self._local_log_level = log_level
        self._local_log_mode = log_mode
        
        self._allure = None
        try:
            import allure
            self._allure = allure
        except ImportError:
            pass
    
    @property
    def log_level(self):
        """获取当前日志级别（优先使用本地配置，否则使用全局配置）"""
        return self._local_log_level or GlobalLogConfig().log_level
    
    @log_level.setter
    def log_level(self, level):
        """设置本地日志级别（支持字符串和列表）"""
        if isinstance(level, str):
            if level in self.LOG_LEVELS:
                self._local_log_level = level
        elif isinstance(level, (list, tuple)):
            valid_levels = [l for l in level if l in self.LOG_LEVELS]
            if valid_levels:
                self._local_log_level = list(valid_levels)
    
    @property
    def log_mode(self):
        """获取当前日志模式（优先使用本地配置，否则使用全局配置）"""
        return self._local_log_mode or GlobalLogConfig().log_mode
    
    @log_mode.setter
    def log_mode(self, mode):
        """设置本地日志模式"""
        if mode in ['simple', 'verbose']:
            self._local_log_mode = mode
    
    def set_log_level(self, level):
        """设置日志级别（支持字符串和列表）"""
        self.log_level = level
        level_str = str(level) if isinstance(level, (list, tuple)) else level
        if GlobalLogConfig().enable_logging:
            self.log_info(f"日志级别已设置为: {level_str}")
    
    def set_log_mode(self, mode: str):
        """设置日志输出模式"""
        self.log_mode = mode
        if GlobalLogConfig().enable_logging:
            self.log_info(f"日志模式已设置为: {mode}")
    
    def _get_timestamp(self):
        """获取当前时间戳字符串"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    
    def _should_log(self, level):
        """判断是否应该记录该级别的日志"""
        if not GlobalLogConfig().enable_logging:
            return False
            
        current_level = self.log_level
        
        if isinstance(current_level, list):
            return level in current_level
        else:
            return self.LOG_LEVELS.get(level, 1) >= self.LOG_LEVELS.get(current_level, 1)
    
    def _log(self, level, message, allure_step=False):
        """内部日志记录方法"""
        if not self._should_log(level):
            return

        timestamp = self._get_timestamp()

        if self.log_mode == 'verbose':
            log_line = f"[{timestamp}] [{level}] [{self.__class__.__name__}] {message}"
        else:
            log_line = f"[{level}] {message}"

        # 终端只打印 ERROR，不打印 INFO/DEBUG（避免刷屏）
        if level in ('WARNING', 'ERROR'):
            print(log_line)

        if self.log_file:
            full_line = f"[{timestamp}] [{level}] [{self.__class__.__name__}] {message}"
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(full_line + '\n')

        # attach 到 Allure（所有级别都 attach，供报告查看）
        if self._allure and GlobalLogConfig().enable_logging:
            try:
                self._allure.attach(log_line, name=f"日志[{level}]",
                                     attachment_type=self._allure.attachment_type.TEXT)
            except Exception:
                pass

        if allure_step and self._allure and level in ('INFO', 'WARNING', 'ERROR'):
            try:
                self._allure.step(message)
            except Exception:
                pass
    
    def log_debug(self, message: str):
        """记录 DEBUG 级别日志"""
        self._log('DEBUG', message, allure_step=False)
    
    def log_info(self, message: str):
        """记录 INFO 级别日志"""
        # 注意：allure_step=False 避免与 yaml step 嵌套太多
        self._log('INFO', message, allure_step=False)
    
    def log_warning(self, message: str):
        """记录 WARNING 级别日志"""
        self._log('WARNING', message, allure_step=True)
    
    def log_error(self, message: str):
        """记录 ERROR 级别日志"""
        self._log('ERROR', message, allure_step=True)
    
    def log_method_call(self, method_name: str, **kwargs):
        """手动记录方法调用详情"""
        if self.log_mode == 'verbose':
            params_str = ", ".join(f"{k}={v!r}" for k, v in kwargs.items())
            self._log('INFO', f"调用方法: {method_name}({params_str})", allure_step=True)
            
            if self._allure:
                try:
                    self._allure.attach(
                        f"方法: {method_name}\n参数:\n" + 
                        "\n".join(f"  {k}: {v!r}" for k, v in kwargs.items()),
                        name=f"调用参数: {method_name}",
                        attachment_type=self._allure.attachment_type.TEXT
                    )
                except Exception:
                    pass
        else:
            self._log('DEBUG', f"调用方法: {method_name}", allure_step=False)
    
    def log_method_return(self, method_name: str, return_value):
        """手动记录方法返回值"""
        if self.log_mode == 'verbose':
            self._log('INFO', f"方法返回: {method_name} -> {return_value!r}", allure_step=True)
            
            if self._allure:
                try:
                    self._allure.attach(
                        f"方法: {method_name}\n返回值:\n  {return_value!r}",
                        name=f"返回值: {method_name}",
                        attachment_type=self._allure.attachment_type.TEXT
                    )
                except Exception:
                    pass
        else:
            self._log('DEBUG', f"方法返回: {method_name}", allure_step=False)
    
    def log_execution_time(self, method_name: str, start_time: float):
        """记录方法执行时间"""
        duration = time.time() - start_time
        if self.log_mode == 'verbose':
            self._log('INFO', f"方法耗时: {method_name} -> {duration:.4f}秒", allure_step=True)
            
            if self._allure:
                try:
                    self._allure.attach(
                        f"方法: {method_name}\n执行耗时: {duration:.4f}秒",
                        name=f"执行耗时: {method_name}",
                        attachment_type=self._allure.attachment_type.TEXT
                    )
                except Exception:
                    pass
        else:
            self._log('DEBUG', f"方法耗时: {method_name} -> {duration:.4f}秒", allure_step=False)
