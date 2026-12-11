# 专用于 sanmu 测试框架的工具（基于底层通用工具,与底层隔离)

import logging
import platform
from pydantic import BaseModel

import global_var as g
from . import framework1 as f1, common as u
logger = logging.getLogger(__name__)

class Ai(BaseModel): # args in
    pass
    #

class Step:
    def step(self):
        # 从item中获取step字典（专用）
        class Args(BaseModel):
            pass

        try:
            s = g.item.current_step # step

            name = list(s)[0]

            args = list(s.values())[0]
            args = args if args else {}

            return {'name': name, 'args': args} # 兼容没有args的情况 # 还是字典灵活些（按需取用）
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    def exec(self, step=None):
        # step执行
        class Args(BaseModel):
            pass
        
        debug_prev = None
        try:
            if step: # not None
                if step['args'].get('debug', False):  # step方式下的debug开关（item方式下的debug开关设置在conftest里）
                    debug_prev = f1.log.level_set(logging.DEBUG)
            else: # None
                step = self.step()

            self.logr(None, step)
            result = f1.func.get('.', step['name'])(step) # code & data（区分“状态码”和“业务数据”），从根目录及子目录遍历所有 framework.yml
            self.logr(result['code'], step)

            item = g.item
            if item is not None: # item方式（非fixture方式）# 从框架角度,还是应该集中到一个路径点保存
                if 'data' in result: 
                    data = result['data']
                    if 'expected' not in step['args']: logger.debug(f"{u.Colors.YELLOW}data{u.Colors.RESET}: {data}") # else, 在assert时一并打印
                    item.data = data
                    #
                if 'data1' in result: item.data1 = result['data1'] # 不同时刻的data # 相比
                if 'client' in result: item.client = result['client'] # client(mqtt专用) # 状态机/基础连接承载
                if 'thread' in result: 
                    if not hasattr(item, 'threads'): item.threads = []
                    item.threads.append(result['thread'])

            return None
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        finally:
            if debug_prev is not None:
                f1.log.level_restore(debug_prev)
        #
    def logr(self, code, step=None): 
        # log status code
        class Args(BaseModel):
            pass

        try:
            if step is None: step = self.step()
            name = step['name']
            args = step['args']

            if code is None: # 没结果，就是入口
                step2 = f"{args['step']}" if isinstance(args, dict) and 'step' in args else ''
                if '~': # step3
                    step3 = ''
                    if isinstance(args, dict) and 'step' in args and isinstance(args['step'], str) and 'proc' in args['step']:
                        step3 = f"/{args.get('name', '')}" if 'name' in args else ''

                if platform.system() == 'Windows': 
                    if step2:
                        logger.info(f"step: {u.Colors.RED}{name}/{step2}{step3}{u.Colors.RESET}, args: {args}")
                    else:
                        logger.info(f"step: {u.Colors.RED}{name}{u.Colors.RESET}, args: {args}")
                else:
                    logger.info(f"step: {u.Colors.RED}{step2}{step3}{u.Colors.RESET}, args: {args}") # ssh之下，没必要重复
            else:
                logger.info(f"status: {code}")
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    #
class Fixture: # 属于测试框架
    def run(self, request, name=None):
        '''
        执行的情况(默认不执行)
            - 2开1(两个开关任开一个)
                # ini 1
                # yml: 有parm, 且(run 1 or skip 0)

        (废弃)不执行的情况(架构上灵活支持skip/run两种互补形式)
            - 显示指示: 有参, 且(run 0 or skip 1)
            - 否则(not), 其余情况均执行
        '''
        try:
            e1 = request.config.getini(name) if name else False # enabled

            '''
            # has, 才会执行 and 后
            # run false / skip true: 默认不执行
            '''
            e2 = hasattr(request, 'param') and (f1.bool_flag(request.param.get('run', False)) == True or f1.bool_flag(request.param.get('skip', True)) == False)

            return e1 or e2
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    def debug(self, request):
        try:
            return f1.bool_flag(request.param.get('debug')) if hasattr(request, 'param') else False
            #
        except Exception as e:
            logger.error(f"{e}")
            raise
            #
        #
    #

s = step = step_o = Step() # 当同时有step字典和step对象时, 用以区分
fixture = Fixture()
