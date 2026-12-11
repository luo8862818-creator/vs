import os
import sys
import time
import logging
import subprocess
from pydantic import BaseModel

from errcode import ec
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

# push
def run_command(command, debug=False):
    """
    执行给定的命令，并捕获任何可能的错误。
    """
    if debug: logger.debug(f"执行命令: {command}")
    try:
        subprocess.run(command, check=True, shell=True, capture_output=True, text=True)
        #
    except subprocess.CalledProcessError as e:
        logger.error(f"命令执行失败: {command}")
        logger.error(str(e))
        raise  # 抛出异常以便上层处理
    #
def has_uncommitted_changes(repo_path):
    """
    检查指定的 Git 仓库是否有未提交的更改。
    """
    try:
        os.chdir(repo_path)
        # 获取工作目录的状态
        status = subprocess.run(
            "git status --porcelain",
            check=True,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return len(status.stdout.strip()) > 0
    except subprocess.CalledProcessError as e:
        logger.error(f"检查未提交更改时出错: {e.stderr.strip()}")
        raise
    #
def push(step=None):
    """
    将本地仓库的更改推送到远程仓库。
    """
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    debug = args.get('debug', False) 

    try:
        repo_path = os.getcwd()
        branch_name = 'master'
        commit_message = '~'

        os.chdir(repo_path)
        if debug: logger.debug(f"已切换到仓库目录: {repo_path}")

        # 检查是否有未提交的更改
        if not has_uncommitted_changes(repo_path):
            if debug: logger.debug(f"没有未提交的更改，不需要推送。")
            return f1.result(ec.SUCCESS)

        # 添加所有文件到暂存区
        run_command("git add .", debug)

        # 提交更改
        run_command(f'git commit -m "{commit_message}"', debug)

        # 推送到远程仓库
        run_command(f"git push -u origin {branch_name}", debug)
        if debug: logger.debug(f"推送操作成功完成")

        return f1.result(ec.SUCCESS)
        #
    except Exception as e:
        logger.error(f"推送过程中发生错误: {str(e)}")
        raise
        #
    #

# pull
def run_git_command(command):
    """执行 Git 命令并返回结果"""
    try:
        result = subprocess.run(
            command,
            check=True,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"错误执行命令: {command}")
        print(f"错误信息: {e.stderr.strip()}")
        sys.exit(1)
    #
def is_git_repository():
    """检查当前目录是否是 Git 仓库"""
    return os.path.exists(".git")
    #
def get_current_branch():
    """获取当前分支名称"""
    return run_git_command("git branch --show-current")
    #
def get_local_commit_hash(branch):
    """获取本地分支的最新提交哈希"""
    return run_git_command(f"git rev-parse {branch}")
    #
def get_remote_commit_hash(branch):
    """获取远程分支的最新提交哈希"""
    return run_git_command(f"git rev-parse origin/{branch}")
    #
def pull(step=None):
    """
    拉取远程仓库最新代码
    """
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    debug = args.get('debug', False) 

    retry = 3
    retry_delay = 5

    for attempt in range(1, retry + 1):
        try:
            if not is_git_repository():
                if debug: print("错误: 当前目录不是 Git 仓库")
                sys.exit(1)
            
            current_branch = get_current_branch()
            if debug: print(f"当前分支: {current_branch}")
            
            if debug: print("正在获取远程仓库最新变更...")
            run_git_command("git fetch --all --prune")
            
            # pull
            local_hash = get_local_commit_hash(current_branch)
            remote_hash = get_remote_commit_hash(current_branch)
            if local_hash != remote_hash:
                if debug: print(f"检测到远程分支 origin/{current_branch} 有更新，正在合并到本地分支...")
                run_git_command("git reset --hard HEAD")

                output = run_git_command(f"git pull origin {current_branch}")
                if debug: print("\n同步完成!")
                if debug: print("拉取结果:")
                if debug: print(output)

                if debug: print("正在赋予所有文件可执行权限...")
                run_git_command("chmod -R +x .")
                #
            else:
                if debug: print("远程仓库没有更新，不需要同步。")
            
            break # 不需要拉取或拉取成功, 退出循环(不再重试)
            #
        except: # 出错, 则过会重试
            if debug: print() # 重试日志分行

            if attempt < retry: time.sleep(retry_delay)
            else: raise

    return f1.result(ec.SUCCESS)
    #
#
