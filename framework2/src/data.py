import logging
from pydantic import BaseModel

from errcode import ec
import global_var as g1
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

# 计算
def count_key(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    key = args.get('key', None)

    try:
        return f1.result(ec.SUCCESS, str(g1.item.data).count(key))
       #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #

# 转换
def type_to(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    data = g1.item.data

    try:
        match args['type']:
            case 'int':
                data = int(data)
            case 'float':
                data = float(data)
            case 'bool':
                if data in ['True', 'False']:
                    data = eval(data)
                else:
                    data = bool(data)
            case 'str':
                data = str(data)
            case 'list':
                data = list(data)
            case 'dict':
                data = dict(data)
            case 'tuple':
                data = tuple(data)

            # 特殊意义
            case 'case':
                data = data.lower() # 默认转小写 (可扩展参数支持转大写)
            case 'has_key':
                if data != '':
                    data = 1
                else:
                    data = 0
            case 'has_err':
                if any(x in data.lower() for x in ['err', 'fail', 'valid']):
                    data = 1 # 便捷yml输入（不采用True）
                else:
                    data = 0

            case _:
                raise ValueError(f"Unknown type: {args['type']}")

        return f1.result(data=data)
        #
    except Exception as e:
        logger.error(e)
        raise
    #
