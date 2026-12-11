import logging
from pydantic import BaseModel

from errcode import ec
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def example(step=None): # 统一一个接口搞定（step）
    class Args(BaseModel):
        a: int
        b: int

    if step is None: step = s.step()
    args = Args(**(step.get('args', {}))) # 是否入参检查
    a = args.a # 采用相应形式
    b = args.b

    try:
        data = a + b # 业务逻辑处理

        return f1.result(ec.SUCCESS, data) # 返回结果
        #
    except Exception as e:
        logger.error(e)
        raise
        #
    #
