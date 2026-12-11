# step默认模块（单名step,无需前缀）
import logging

import global_var as g
from errcode import ec
from utils import framework1 as f1
logger = logging.getLogger(__name__)

def some(step=None): # any
    return f1.result(ec.SUCCESS, [{'some': 'some'}])
    #
def fail(step=None):
    raise
    #
