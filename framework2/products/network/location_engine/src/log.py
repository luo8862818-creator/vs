import re
import time
import logging
import platform
from pathlib import Path
from typing import Union
from pathlib import Path
from pydantic import BaseModel

from errcode import ec
from ... import global_var as g
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

class Txt:
    """文本处理器"""
    def __init__(self, text: str = ""):
        """
        初始化文本处理器
        
        参数:
        text: 要处理的文本
        """
        self.text = text
    
    def filter_by_pattern(self, step=None):
        class Args(BaseModel):
            pass
            #

        if step is None: step = s.step()
        args = step.get('args', {})
        pattern = args.get('pattern', r"^(?!.*\['err', 'invalid', 'fail'\]).*(err|fail|valid).*")
        ignore_case = args.get('ignore_case', True)
        reverse = args.get('reverse', False)
        debug = args.get('debug', False)
        debug_filter = args.get('debug_filter', False)

        try:
            # 都打才打
            if debug and debug_filter: debug = True
            else: debug = False

            if pattern is None: pattern = r"^(?!.*\['err', 'invalid', 'fail'\]).*(err|fail|valid).*" # 含err|fail|valid, 但不含['err', 'invalid', 'fail']
            if debug: logger.debug(f'args, text: {self.text}, pattern: {pattern}')

            flags = re.IGNORECASE if ignore_case else 0
            
            # 如果pattern已经是编译好的正则表达式对象,直接使用
            if isinstance(pattern, re.Pattern):
                regex = pattern
            else:
                regex = re.compile(pattern, flags)
                
            lines = self.text.splitlines() if self.text else []
            if reverse: lines = reversed(lines)
            code = ec.FAIL
            for line in lines:
                if regex.search(line):
                    if platform.system() != 'Windows': print(line.strip()) # linux output
                    code = ec.SUCCESS
                    break # 匹配到一条,就返回
            
            return f1.result(code=code) # 还是要匹配result框架的
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    filter = filter_by_pattern # 别名 # 替代内置?

    def filter_u(self, step=None): # until_founded_or_timeout
        class Args(BaseModel):
            pass
            #

        if step is None: step = s.step()
        args = step.get('args', {})
        interval = args.get('interval', 5)
        timeout = args.get('timeout', 60)
        Pattern = args.get('Pattern', r"^(?!.*\['err', 'invalid', 'fail'\]).*(err|fail|valid).*")
        reverse = args.get('reverse', False)
        debug = args.get('debug', False)
        debug_filter = args.get('debug_filter', False)

        try:
            start_time = time.time()
            while time.time() - start_time < timeout:
                # 重新读取文件内容（关键修改）
                if hasattr(self, 'path') and self.path.exists():
                    try:
                        with open(self.path, 'r', encoding='utf-8') as f:
                            self.text = f.read()
                    except UnicodeDecodeError:
                        with open(self.path, 'r', encoding='gbk') as f:
                            self.text = f.read()

                result = self.filter(step={'args': {'Pattern': Pattern, 'reverse': reverse, 'debug_filter': debug_filter, 'debug': debug}})
                code = result['code']
                if code == ec.SUCCESS: break

                time.sleep(interval) # 不能采用进度条方式（linux下sleep进度条不会实时输出,最后统一输出）

            return f1.result(code=code) # 还是要匹配result框架的
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    #
class TxtFile(Txt):
    """文件文本处理器"""
    def __init__(self, path: Union[str, Path]):
        """
        初始化文件文本处理器
        
        参数:
        path: 文件路径
        """
        self.path = Path(path)
        
        # 读取文件内容
        if self.path.exists():
            try:
                with open(self.path, 'r', encoding='utf-8') as f:
                    text = f.read()
            except UnicodeDecodeError:
                with open(self.path, 'r', encoding='gbk') as f:
                    text = f.read()
        else:
            text = ""
        
        # 调用父类初始化
        super().__init__(text)
    #
class LazyTxtFile:
    """
    懒加载的 TxtFile 代理

    log特别处理
        将模块级实例化改为懒加载：这样既能解决 MemoryError, 又不需要修改调用方代码。
    """
    def __init__(self, path_getter):
        """
        初始化懒加载代理

        参数:
            path_getter: 可调用对象，用于获取文件路径，在被调用时返回路径字符串或 Path 对象
                        使用 lambda 延迟求值，避免模块导入时立即读取文件
        """
        self._path_getter = path_getter
        self._instance = None
    
    def _get_instance(self):
        """
        获取 TxtFile 实例（懒加载）

        首次调用时通过 path_getter 获取路径并创建 TxtFile 实例，
        后续调用直接返回已缓存的实例。

        返回:
            TxtFile: 文本文件处理器实例
        """
        if self._instance is None:
            self._instance = TxtFile(self._path_getter())
        return self._instance
    
    def __getattr__(self, name):
        """
        属性访问代理

        将未定义的属性访问转发给内部的 TxtFile 实例。
        如果实例尚未创建，会触发 _get_instance() 完成懒加载。

        参数:
            name: 属性名称

        返回:
            内部实例的对应属性值

        异常:
            AttributeError: 内部实例中也不存在该属性时抛出
        """
        return getattr(self._get_instance(), name)
        #
    def __setattr__(self, name, value):
        """
        属性设置代理

        对内部维护的 _path_getter 和 _instance 属性直接设置；
        对其他属性的设置转发给内部的 TxtFile 实例。

        参数:
            name: 属性名称
            value: 要设置的值
        """
        if name in ('_path_getter', '_instance'):
            super().__setattr__(name, value)
        else:
            setattr(self._get_instance(), name, value)    
    #

log = LazyTxtFile(lambda: g.e.path_log()) 
