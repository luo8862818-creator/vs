import json
import time
import logging
import paramiko
from tqdm import tqdm
from colorama import Fore, Style
from pydantic import BaseModel

from errcode import ec
from .. import global_var as g
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

if '~': # 二级全局日志屏蔽
    _logger_names = [
        'paramiko',
        # 'paramiko.transport',
        # 'paramiko.transport.channel',
        # 'paramiko.transport.client',
        # 'paramiko.hostkeys',
        # 'paramiko.auth_handler',
        # 'paramiko.ssh_exception',

        'urllib3',
        # 'urllib3.connectionpool',
    ]
    for _pn in _logger_names:
        _lg = logging.getLogger(_pn)

        try:
            _lg.handlers.clear()
        except Exception:
            _lg.handlers[:] = []

        _lg.addHandler(logging.NullHandler())
        _lg.setLevel(logging.CRITICAL)
        _lg.propagate = False

def ssh(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    debug_ssh = args.get('debug_ssh', False)

    client = None
    try:
        if '~': # 一进
            # logger.debug(f'args: {locals()}')
            pass
            #
        if '~': # 转base64编码的字符串(避免转义问题)
            params_str = json.dumps(args)
            import base64
            params_b64 = base64.b64encode(params_str.encode()).decode()

            commands = [
                'conda activate any',
                f'cd {g.cfg['E']['Arm']['HOME']}/vs',
                f'python ./framework2/src/ssh_main.py --args=\"{params_b64}\"', 
            ]
            #
        if '~': # 核心业务逻辑（+ 屏蔽paramiko的日志输出）
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            arch = g.cfg['E']['ARCH']
            engine = g.cfg['E'][arch]
            client.connect(engine['IP'], 22, engine['USER'], engine['PASSWORD'])

            # 将命令连接成一个字符串执行
            command_string = ' && '.join(commands)
            stdin, stdout, stderr = client.exec_command(command_string)
            
            code = stdout.channel.recv_exit_status() # 统一命名result, 代表业务是否成功
            out = stdout.read().decode('utf-8').strip() # 先strip(), 以便后面'\n'处理 # stdout
            err = stderr.read().decode('utf-8').strip() # stderr
            #
        if '~': # 一出
            eof_o = '\n' if '\n' in out else ''
            eof_e = '\n' if '\n' in err else ''
            if debug_ssh: logger.debug(f"\nstatus: {code} \nout: {eof_o}{out} \nerr: {eof_e}{err}")
            #

        return f1.result(code=code, data=out) # data={'out': out, 'err': err} # 有点干扰（可读性差）
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    finally:
        if client is not None: client.close()
        #
    #
def sleep(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    seconds = args.get('seconds', 5)
    desc = args.get('desc', None)

    try:
        if f1.bool_flag(g.cfg['LOG']['DEBUG']['SLEEP_PROGRESS']) and seconds > 1: 
            for _ in tqdm(range(int(seconds)), desc=desc):
                time.sleep(1)
        else: # < 1s, 已经很快了, 不用进度条
            time.sleep(seconds)

        return f1.result(ec.SUCCESS)
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def manual(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    prompt = args.get('prompt', None)

    try:
        if f1.bool_flag(g.cfg['MANUAL']):
            def _input_with_color(prompt, color=Fore.RED):
                return input(f"{color}{prompt}{Style.RESET_ALL}")
                #

            # _input_with_color(f"manual operation: {prompt}, then press return to continue...", Fore.CYAN) # 经验证: 加空格方案难以对齐

            logger.info(f"manual operation: {Fore.CYAN}{prompt}{Fore.RESET}, then press return to continue...")
            input()

        return f1.result(ec.SUCCESS)
       #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
