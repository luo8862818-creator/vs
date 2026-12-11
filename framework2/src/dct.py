import json
import logging
from pydantic import BaseModel

from errcode import ec
import global_var as g1
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

'''
    - dct::has_keys:
        paths:
            - acc
            - zoneID
            - subZoneID
'''
def has_keys(step=None): # 支持嵌套 (单层为其特例)
    """
    检查字典是否包含多个嵌套键
    :param step: 框架步骤,args 中包含 paths 列表和可选的 debug
        每个 path 必须从数据最外层开始填写，使用点号分隔层级，例如 "user.profile.name"；
        只填写目的层 key（例如 "name"）时，仅检查最外层是否存在该 key
    :return: 框架标准结果,data 为布尔值，所有 path 都存在时为 True
    """
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    paths = args.get('paths', [])
    if isinstance(paths, str): paths = [paths]
    debug = args.get('debug', False)
    dct = g1.item.data

    try:
        result = isinstance(dct, dict) and bool(paths)
        for path in paths:
            current = dct
            for key in path.split('.'): # 逐层检查
                if isinstance(current, dict) and key in current:
                    current = current[key]
                elif isinstance(current, list) and key.isdigit() and int(key) < len(current):
                    current = current[int(key)]
                else:
                    result = False
                    break

        return f1.result(ec.SUCCESS, result)
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
    #

def get(step=None): # 从嵌套的数据结构中通过点分隔的路径获取值 (单层为其特例)
    """
    从嵌套的数据结构中通过点分隔的路径获取值
        支持 3 种参数传入方式
    
    支持的数据类型: 
    - 字典(dict): 通过键名访问
    - 列表(list): 通过索引访问(路径中需使用数字)
    - JSON字符串: 自动解析为Python对象后再继续访问

    path 要求:
    - 必须从数据最外层开始填写完整路径，例如 "user.profile.name"
    - 只填写目的层 key 时，仅适用于该 key 位于最外层的情况
    
    Args:
        data: 要查询的嵌套数据结构,可以是dict、list或JSON字符串
        path: 点分隔的路径字符串,例如 "user.address.city" 或 "data.items.0.name"
        debug: 是否打印调试信息,默认为False
    
    Returns:
        路径对应的值,如果路径不存在则可能抛出KeyError或IndexError
    """        
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    path = args.get('path', '')
    default = args.get('default', None) 
    debug = args.get('debug', False)
    dct = g1.item.data

    try:
        if not isinstance(dct, dict): # 合法
            data = default
        else:
            if has_keys(step={'args': {'paths': [path]}})['data']:
                keys = path.split('.')
                data = dct
                for key in keys: # 逐级去取
                    if isinstance(data, str): data = json.loads(data)

                    if isinstance(data, list):
                        data = data[int(key)]
                    elif isinstance(data, dict): 
                        data = data[key]
            else:
                data = default

        return f1.result(ec.SUCCESS, data)
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #

def vlist(step=None): # extract_values_to_list
    """
    提取字典值列表的回调函数。
    
    从当前项的数据字典 `g1.item.data` 中提取所有值，并以列表形式返回。
    函数名 `vlist` 即 "values list" 之意（别名 extract_values_to_list）。
    
    参数:
        step (dict, 可选): 包含步骤信息的字典，默认为 None。
            若为 None，则通过 s.step() 获取当前步骤。
            目前函数体内未使用该参数的 'args' 内容（已预留 args 解析结构，
            供后续扩展使用）。
    
    返回:
        Result: 成功时返回 f1.result(data=list(dct.values()))，
            其 data 字段为 `g1.item.data` 字典所有值组成的列表。
    
    异常:
        Exception: 捕获并记录日志后重新抛出任何执行过程中出现的异常。
    
    副作用:
        无（仅读取 g1.item.data，不修改任何状态）。
    """    
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    dct = g1.item.data

    try:
        return f1.result(data=list(dct.values()))
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
