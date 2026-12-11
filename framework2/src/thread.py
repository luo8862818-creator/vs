import logging
import threading
from pydantic import BaseModel

import global_var as g1
from .. import global_var as g2
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def start(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    target = args['target']

    try:
        # 再次往item里合入'target的缺省参数'?

        t = threading.Thread(target=f1.func.get('.', target), args=()) # 必须逗号（单元素元组，逗号是元组的标识符）# 空元组（未传入step,直接item）
        t.start()

        return f1.result(thread=t) # 统一到result框架（存起来,以便后续step使用）
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def join(step=None):
    '''
    多个线程 → 应该先全部 start, 再统一 join
    否则(单个start后立即join)，失去了多线程的并发意义，因为主线程会阻塞直到当前线程执行完毕，等价于同步调用。
    '''
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    item = g1.item

    try:
        for t in getattr(item, 'threads', []):
            t.join()
        del item.threads

        return f1.result(data=g2.q.get())
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
