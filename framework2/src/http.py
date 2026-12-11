import time
import logging
import requests
from urllib.parse import urlparse
from pydantic import BaseModel, Field, field_validator

from errcode import ec
from utils import framework1 as f1
from utils.sanmu import step as s
from . import common as c
logger = logging.getLogger(__name__)

def gets_pre(step=None):
    """
    周期性尝试GET请求指定URL,直到成功或超时 (要么成功要么抛错)

    兼容item和args两种参数传入方案
        item: 与pytest紧密绑定的
        args: 非pytest环境下 (无法创建item)
    
    Args:
        url: URL地址,不能包含'None'字符串
        interval: 每次重试之间的等待间隔(秒),默认为5
        timeout: 总超时时间(秒),默认为6000秒
    
    Raises:
        TimeoutError: 当在超时时间内无法成功访问URL时抛出
        ValueError: 当url参数包含'None'字符串时抛出(由ArgsM验证器触发)
    
    Examples:
        >>> gets_pre("http://example.com", interval=2, timeout=30)
        >>> gets_pre("http://api.example.com/health", interval=1)
    
    Note:
        函数会忽略所有requests请求异常,持续重试直到成功或超时
        每次请求的超时时间固定为5秒
    """
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    url = args.get('url', '')
    interval = args.get('interval', 5)
    timeout = args.get('timeout', 6000) 

    try:
        class ArgsM(BaseModel):
            url: str = Field(..., description="URL地址, 不能包含'None'字符串")
        
            @field_validator('url')
            @classmethod
            def url_not_contain_none(cls, v: str) -> str:
                if 'None' in v:
                    raise ValueError('url cannot contain the string "None"')
                return v
            
            @field_validator('url')
            @classmethod
            def url_port_valid(cls, v: str) -> str: # 端口合法性检查
                parsed = urlparse(v)
                port = parsed.port

                # 如果没有端口（默认端口），跳过验证（或根据需要处理）
                if port is None:
                    return v

                # 端口范围：1 - 65535
                if not (1 <= port <= 65535):
                    raise ValueError(f'Invalid port number {port}. Port must be between 1 and 65535.')

                return v            
            #
        ArgsM(url=url)
        
        start_time = time.time()
        while True: # 周期性try
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Timeout after {timeout} seconds while waiting for {url}")
            
            try:
                response = requests.get(url, timeout=5)
                response.raise_for_status()  # 如果响应状态码不是200,会抛出异常
                return f1.result(ec.SUCCESS)
                #
            # except requests.exceptions.RequestException as e:
            except Exception as e:
                c.sleep({'seconds': interval})
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    # finally: # 会影响最后的结果（fail/pass）
        # return result
        #
    #
def gets(step=None):
    '''
    动词作名称, 多次get (含单次get) 
    只负责最原始数据的获取/收集 (数据处理作为单独的step <逻辑清晰/且可能提高复用度>)
    '''
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    url = args.get('url', '')
    interval = args.get('interval', 5)
    timeout = args.get('timeout', 0) # 0 表示只 do 一次

    try:
        start_time = time.time()
        datas = []
        while True: # 至少 do 一次
            try:
                response = requests.get(url)
                response.raise_for_status()
            except requests.exceptions.ConnectionError as e:
                logger.debug(f"Failed to access {url}, error: {e}")
                break
            except Exception as e:
                logger.error(f"Failed to access {url}, error: {e}")
                break

            data = response.json()
            datas.append(data)

            if (time.time() - start_time) > timeout: break # timeout = 0, 表示只 do 一次
            c.sleep(step={'args': {'seconds': interval}})

        return f1.result(ec.SUCCESS, datas[0] if len(datas) == 1 else datas)
        #
    except Exception as e:
        logger.error(f"Failed to get data from {url}, error: {e}")
        raise
        #
    #
