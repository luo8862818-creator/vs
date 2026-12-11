# 一级框架专用工具（比如，供sanmu调用）

import os
import logging
import importlib
import subprocess
from pydantic import BaseModel

from errcode import ec
from . import common as u
logger = logging.getLogger(__name__)

class Proc:
    def popen(self, cmd):
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        
        return process
        #
    #
class Func:
    def _find_framework_files(self, root_dir):
        class Args(BaseModel):
            pass

        if not os.path.isabs(root_dir):
            root_dir = os.path.abspath(root_dir)

        framework_files = []
        for dirpath, _, filenames in os.walk(root_dir):
            for filename in filenames:
                lower_name = filename.lower()
                if lower_name.startswith('test_'):
                    continue
                if lower_name.endswith(('.yml', '.yaml')) and 'framework' in lower_name:
                    framework_files.append(os.path.join(dirpath, filename))

        # use deeper paths first so more specific module configs override higher-level ones
        framework_files.sort(key=lambda p: (-p.count(os.sep), p))
        return framework_files
        #
    def get(self, funcs_file, target):
        class Args(BaseModel):
            pass
        
        try:
            if os.path.isdir(funcs_file):
                search_root = os.path.abspath(funcs_file)
                funcs_files = self._find_framework_files(search_root)
                if not funcs_files:
                    raise FileNotFoundError(f"No framework.yml found under {search_root}")
            else:
                if not os.path.isfile(funcs_file):
                    raise FileNotFoundError(f"framework.yml not found: {funcs_file}")
                funcs_files = [funcs_file]

            if '::' in target: # 格式: "module::function_path"
                module_key, call_path = target.split('::', 1) # call_path # module_key(call_path所属模块的全局唯一标识[在framework.yml中配置])

                search_area = search_root if 'search_root' in locals() else funcs_file
                for funcs_file in funcs_files:
                    config = u.yml.load(funcs_file) or {}
                    module_prefix = config.get(module_key)

                    # 没找到，继续找
                    if module_prefix is None:
                        continue

                    # 找到了
                    module_path = f'{module_prefix}.{module_key}' # module_path(call_path所属模块的完整路径)
                    module = importlib.import_module(module_path)
                    break
                    #
                else: # 和 for 配对 [在 for 循环正常结束（没有执行 break）时才会执行]
                    raise LookupError(f"module key '{module_key}' not found in any framework.yml under {search_area}")
                    #
                #
            else: # 格式: 仅函数名，默认使用 steps.common 模块
                module_path = 'src.common'
                call_path = target
                module = importlib.import_module(module_path)
                #

            parts = call_path.split('.') # 比如 "class1.func1"
            func = module
            for part in parts:
                if not hasattr(func, part):
                    raise AttributeError(f"{func.__name__ if hasattr(func, '__name__') else func} has no attribute '{part}' for target '{target}'")
                func = getattr(func, part)

            return func
            #
        except Exception as e:
            logger.error(f"func: {target} not found, {e}")
            raise
            #
        #

class Log:
    def level_set(self, level):
        root = logging.getLogger()

        prev = {
            'logger_level': logger.level,
            'root_level': root.level,
            'handler_levels': [(h, h.level) for h in root.handlers],
        }

        logger.setLevel(level)
        root.setLevel(level)
        for h in root.handlers:
            h.setLevel(level)

        return prev
        #
    def level_restore(self, prev):
        root = logging.getLogger()

        logger.setLevel(prev['logger_level'])
        root.setLevel(prev['root_level'])
        for h, level in prev['handler_levels']: h.setLevel(level)
        #

proc = Proc()
func = Func()

log = Log()

def result(code=ec.SUCCESS, data=None, data1=None, client=None, thread=None): 
    '''
    # conf < exec < src: step结果返回机制
        # 应用上,框架专用（虽然实现上,确实可底层通用）

    # data1: data拷贝
    # client: mqtt专用
    # thread: 多线程框架专用（返回其中一个）
    '''
    result = {"code": code}

    if data is not None: result["data"] = data # not None（可以''等）
    if data1 is not None: result["data1"] = data1
    if client is not None: result["client"] = client
    if thread is not None: result["thread"] = thread

    return result
    #
def bool_flag(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() not in ('false', '0', 'no', 'off', '')
    if value is None:
        return False
    
    return bool(value)
    #
