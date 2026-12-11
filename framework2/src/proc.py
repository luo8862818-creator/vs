import logging
import subprocess
from pydantic import BaseModel

from errcode import ec
from .. import global_var as g
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def run(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    name = args.get('name', None)

    try:
        for cmd in g.cmds_get(args):
            r = subprocess.run(
                cmd, 
                shell=True, 
                # stdout=subprocess.DEVNULL, # 可抑制pushd/popd输出
                # stderr=subprocess.DEVNULL,
                capture_output=True, # 等同于设置 stdout=subprocess.PIPE, stderr=subprocess.PIPE
                text=True, # 自动解码为字符串
                # check=True, # 自动抛出异常
            )
            logger.debug(f"process {name} run \ncmd: {cmd} \ncode: {r.returncode} \nerr: \n{r.stderr.strip()}")
            print(f'{r.stdout.strip()}') # linux下的输出
            #
        return f1.result(ec.SUCCESS)
        #
    except Exception as e:
        logger.error(f"process {name} run failed: {e}")
        raise
        #
    #
#
