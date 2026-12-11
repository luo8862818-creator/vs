import os
import pytest

def generate_report():
    """
    Allure 测试报告自动化生成系统
    ============================

    功能概述
    --------
    本函数实现测试执行的完整流水线：
    1. 自动执行 pytest 测试套件
    2. 生成 Allure 可视化测试报告
    3. 在默认浏览器中展示报告

    环境要求
    -------
    ### 基础依赖
    - Python 3.13+
    - JDK 11+ (Allure 依赖)
    - Python 包(参见 requirements.txt)

    ### 环境配置
    ```bash
    # 安装 Allure 命令行工具
    # macOS
    brew install allure

    # Windows (需管理员权限)
    scoop install allure
    ```
    项目结构规范
    ----------
    project-root/
    ├── .venv/                  # Python 虚拟环境目录           
    │   ├── bin/                
    │   └── Lib/                
    │
    ├── scripts/                # 脚本文件目录
    │
    ├── utils/                  # 工具库
    │
    ├── tests/                  # 测试用例主目录
    │   ├── api/                # API测试用例目录  
    │   ├── functional/         # 功能测试用例目录           
    │   └── performance/        # 性能测试用例目录      
    │ 
    ├── datas/                  # 测试数据管理中心
    │   ├── organized_datas/    # 结构化测试数据            
    │   └── original_datas/     # 原始数据仓库  
    │
    ├── commons/                # 公共组件库
    │   ├── atomic_action/      # 原子操作库              
    │   ├── business_action/    # 业务操作库              
    │   └── config_loader/      # 配置加载器
    │
    ├── libs/                   # 需要测试的算法库
    │
    ├── report/                 # 测试报告输出目录
    ├── temps/                  # 临时工作目录
    ├── logs/                   # 系统运行日志
    ├── test_output/            # 测试过程产出物  
    │ 
    ├── config.yaml             # 主配置文件（YAML格式）
    ├── conftest.py             # Pytest全局夹具配置
    ├── main.py                 # 应用主入口
    ├── pytest.ini              # Pytest配置文件  
    └── requirements.txt        # 依赖清单
    ------

    使用场景：
    >>> generate_report()  # 通常在CI/CD管道或本地测试后调用
    
    实现细节：
    - pytest.main() 执行时会自动生成Allure需要的临时数据到./temps目录
    - --clean 参数会清空之前生成的报告
    - 最终报告将保存在./report目录
    
    注意事项：
    1. Windows系统可能需要配置allure.bat到PATH
    2. 如果测试失败，返回码不会中断程序执行
    3. 浏览器打开可能需要3-5秒延迟
    """

    # 执行pytest测试并生成Allure原始数据
    pytest.main(["--alluredir=temps"]) 

    # 转换原始数据为可视化报告（强制清空旧报告）
    os.system("allure generate temps -o report --clean")
    
    # 自动打开默认浏览器展示报告
    os.system("allure open report")