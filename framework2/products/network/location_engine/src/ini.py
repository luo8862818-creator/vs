import logging
import configparser
from pydantic import BaseModel

from ... import global_var as g
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def set(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    section = args['section']
    key = args['key']
    value = str(args['value']) # 确保字符串

    try:
        config = configparser.ConfigParser()
        config.optionxform = str  # 保留原始大小写
        config.read(g.e.path_ini(), encoding='utf-8')
        
        if not config.has_section(section): config.add_section(section)
        config.set(section, key, value)

        with open(g.e.path_ini(), 'w', encoding='utf-8') as configfile: config.write(configfile)

        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def sets(step=None): # s,复数,一次设置多个
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    ini = args['ini']

    try:
        config = configparser.ConfigParser()
        config.optionxform = str  # 保留原始大小写
        config.read(g.e.path_ini(), encoding='utf-8')

        for section, values in ini.items():
            if not config.has_section(section): config.add_section(section)
            for key, value in values.items():
                config.set(section, key, str(value))

        with open(g.e.path_ini(), 'w', encoding='utf-8') as configfile: config.write(configfile)

        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def get(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    section = args['section']
    key = args['key']

    try:
        # 创建 ConfigParser 对象
        config = configparser.ConfigParser()

        # 读取 pytest.ini 文件
        config.read(g.e.path_ini(), encoding='utf-8')

        # 获取 key 的值
        return f1.result(data=config.get(section, key))
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
#
