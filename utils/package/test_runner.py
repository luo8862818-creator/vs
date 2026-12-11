#!/usr/bin/env python3
"""
测试运行器脚本：作为 pytest 的包装器，用于在打包后的单文件 exe 中运行测试
主要功能：
1. 确保打包后的程序能正确找到测试文件和依赖包
2. 将传入的参数原样传递给 pytest
3. 禁用 .pyc 字节码文件生成（避免污染源代码目录）
"""
import os
import sys
from pathlib import Path
import pytest

'''禁用 Python 自动生成 .pyc 字节码文件
    # 原因：
    # 1. 避免在源代码目录中产生额外的缓存文件
    # 2. 在打包后的 exe 环境中，写入 .pyc 可能失败（只读文件系统）
    # 3. 保持构建目录的整洁
'''
sys.dont_write_bytecode = True

def _ensure_package_root():
    """
    确保打包后的程序能正确导入项目模块
    
    问题背景：
    - 在 PyInstaller 打包的单文件 exe 中，Python 的 sys.path（模块搜索路径）
      可能不包含项目根目录
    - 测试文件通常需要导入被测模块，如果路径不正确会导致 ImportError
    
    解决方法：
    - 将当前工作目录（cwd）和 exe 所在目录（bundle_root）添加到 sys.path 开头
    - 优先级：当前工作目录 > exe 所在目录
    """
    
    '''获取 exe 文件所在目录（如果是打包后的程序）
        # sys.argv[0] 是脚本路径或 exe 路径
        # .resolve() 获取绝对路径，.parent 获取父目录
    '''
    bundle_root = Path(sys.argv[0]).resolve().parent
    
    # 获取当前工作目录（用户执行程序时的目录）
    cwd = Path(os.getcwd()).resolve()
    
    # 遍历两个路径，将它们添加到 Python 模块搜索路径
    for path in (cwd, bundle_root):
        # 检查路径是否存在（避免添加不存在的路径）
        if path.exists() and str(path) not in sys.path:
            '''插入到 sys.path 的最前面（优先级最高）
                # 这样 Python 会优先在这些目录中查找模块
            '''
            sys.path.insert(0, str(path))
    #
def main():
    """
    主函数：执行 pytest 并传递所有命令行参数
    
    工作流程：
    1. 调用 _ensure_package_root() 确保路径正确
    2. 调用 pytest.main() 执行测试
    3. 将当前脚本接收到的所有参数（sys.argv[1:]）传递给 pytest
    4. 返回 pytest 的退出码（0 表示测试通过，非 0 表示有失败）
    """
    
    # 确保项目根目录在 Python 模块搜索路径中
    _ensure_package_root()
    
    '''调用 pytest 的主入口函数
        # sys.argv[1:] 是用户传递给测试运行器的所有参数（如 -v, -k, tests/ 等）
        # pytest.main() 返回整数退出码，0 表示成功，非 0 表示失败
    '''
    return pytest.main(sys.argv[1:])

if __name__ == "__main__":
    # 脚本入口点：当直接运行此脚本（或打包后的 exe）时执行

    # 调用 main() 并以其返回值作为进程退出码
    # raise SystemExit() 会终止进程并返回指定状态码
    raise SystemExit(main())
