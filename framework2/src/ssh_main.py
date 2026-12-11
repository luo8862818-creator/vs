# ssh上去后的任务入口

import os
import sys
import ast
import json
import base64
import logging
import argparse

'''
# 把当前工作目录加入路径(pytest方式运行时会自动添加当前目录到sys.path)
# 在正式代码中更推荐使用相对导入或安装包的方式，而不是频繁修改 sys.path。
'''
sys.path.insert(0, os.getcwd())
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def task_arg_parse(args):
    if not args: return ''

    # 首先尝试base64解码
    try:
        # 如果是base64编码的字符串
        decoded = base64.b64decode(args).decode('utf-8')
        return json.loads(decoded)
    except (base64.binascii.Error, UnicodeDecodeError, json.JSONDecodeError):
        # 如果不是base64编码，尝试直接解析
        pass

    # 尝试JSON解析
    try:
        return json.loads(args)
    except json.JSONDecodeError:
        # 尝试Python字面量解析
        try:
            return ast.literal_eval(args)
        except (SyntaxError, ValueError):
            # 如果都失败，返回原始字符串
            return args
    #
def cli_arg_preproc(): # 预处理
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('--args', type=str, help='ssh task args', required=False)

    args_cli = parser.parse_args() # 命令行传入的所有参数
    return task_arg_parse(args_cli.args)
    #
#
def main():
    try:
        args = cli_arg_preproc()

        if f1.bool_flag(args.get('debug', False)): # ssh上去后的debug开关
            logging.basicConfig(level=logging.DEBUG) # 日志输出到stderr, print输出到stdout

        s.exec(step={'name': args['step'], 'args': args})
        #
    except Exception as e:
        logger.error(f'error: {e}')
        #
    #

if __name__ == '__main__':
    main()
