import os
import time
import types
import logging
from datetime import datetime
from typing import Optional


class GlobalLogConfig:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._log_level = 'INFO'
            cls._instance._log_mode = 'simple'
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

                result = func(*args, **kwargs)
                duration = time.time() - start

                if global_config.log_mode == 'verbose':
                    if isinstance(result, (int, float, str, bool, type(None))):
                        result_repr = repr(result)
                    else:
                        result_repr = f"<{type(result).__name__}>"
                    if isinstance(result, (list, tuple, dict)):
                        result_repr = repr(result)[:100] + "..." if len(repr(result)) > 100 else repr(result)
                    log_info(f"[自动日志] 返回: {method_name} -> {result_repr} (耗时: {duration:.4f}秒)")
                else:
                    log_debug(f"[自动日志] {method_name} 执行完成 (耗时: {duration:.4f}秒)")

                return result
            except Exception as e:
                duration = time.time() - start
                log_error(f"[自动日志] 异常: {method_name} -> {type(e).__name__}: {e} (耗时: {duration:.4f}秒)")
                raise

        return wrapper


class Logger(AutoLog):
    LOG_LEVELS = {
        'DEBUG': 0,
        'INFO': 1,
        'WARNING': 2,
        'ERROR': 3
    }

    def __init__(self, log_file: Optional[str] = None, log_level: str = None, log_mode: str = None, enable_file_log: bool = True):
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

    def _get_effective_log_level(self):
        global_config = GlobalLogConfig()
        return self._local_log_level if self._local_log_level is not None else global_config.log_level

    def _get_effective_log_mode(self):
        global_config = GlobalLogConfig()
        return self._local_log_mode if self._local_log_mode is not None else global_config.log_mode

    def _should_log(self, level):
        effective_level = self._get_effective_log_level()
        if isinstance(effective_level, list):
            return level in effective_level
        return self.LOG_LEVELS.get(level, 1) >= self.LOG_LEVELS.get(effective_level, 1)

    def _log(self, level, message, allure_step=False):
        global_config = GlobalLogConfig()
        if not global_config.enable_logging:
            return

        if not self._should_log(level):
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level}] [{self.__class__.__name__}] {message}"

        print(log_line)

        if self.log_file:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_line + '\n')

        if allure_step and self._allure and level in ('INFO', 'WARNING', 'ERROR'):
            try:
                self._allure.step(message)
            except Exception:
                pass

    def log_debug(self, message: str):
        self._log('DEBUG', message, allure_step=False)

    def log_info(self, message: str):
        self._log('INFO', message, allure_step=True)

    def log_warning(self, message: str):
        self._log('WARNING', message, allure_step=True)

    def log_error(self, message: str):
        self._log('ERROR', message, allure_step=True)

    def log_method_call(self, method_name: str, **kwargs):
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

    def log_method_return(self, method_name: str, return_value):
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

    def log_execution_time(self, method_name: str, start_time: float):
        duration = time.time() - start_time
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