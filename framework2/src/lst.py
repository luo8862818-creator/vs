import logging
from pydantic import BaseModel

import global_var as g1
from errcode import ec
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def first(step=None):
    # 取第一个(原结果确定就一个,则不需要,否则确保下)

    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    lst = g1.item.data

    try:
        if isinstance(lst, list) and len(lst) > 0:
            data = lst[0]
        else:
            data = lst # 无需处理

        return f1.result(ec.SUCCESS, data)
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
def update(step=None): # 值变更次数
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    lst = g1.item.data

    try:
        return f1.result(ec.SUCCESS, len(set(lst)) - 1)
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
def occur(step=None): # 各值出现的次数
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    lst = g1.item.data

    try:
        counts = {}
        for i in lst:
            counts[i] = counts.get(i, 0) + 1

        return f1.result(ec.SUCCESS, counts)
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
def remove_fl(step=None): # remove_first_last
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    lst = g1.item.data

    try:
        if len(lst) <= 2:
            return []
        return f1.result(data=lst[1:-1])
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
def maxmin(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    lst = g1.item.data

    try:
        return f1.result(data=(max(lst), min(lst)))
        #
    except Exception as e:
        logger.error(f'{e}')
        raise
        #
    #
