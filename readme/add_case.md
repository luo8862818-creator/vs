[](..\README.md)

# 三步曲

在'相应层级相应模块文件'中进行
- 定义 (yml形式)
- 实现
- 映射（yml → py）（注意同步更新yml用例中的step前缀）

其他
- 入参检查
- 运行设置

# 示例（framework1 some）

- 顶层（framework1下）
- 采用默认映射（step仅需名，无需前缀）

[定义](..\tests\test_some.yml)
[实现](..\src\common.py)
[映射]()(默认 src.common)

# 示例（framework2 push）

[定义](..\framework2\conftest.py#L14)

[实现](..\framework2\src\common.py)#L44
[global_var](..\framework2\global_var.py)

[映射](..\framework2\tests\framework.yml#L1)

# 示例（product1 example）

需framework1支持
[定义/yml](..\framework2\products\product_type\product1\tests\test_framework1.yml)
[定义/py/同名fixture](..\conftest.py#L299)
[定义/py/同名fixture](..\framework2\products\product_type\product1\tests\conftest.py#L9)

需framework2支持 (+push)
[定义/yml](..\framework2\products\product_type\product1\tests\test_framework2.yml)

[实现](..\framework2\products\product_type\product1\src\common.py#L7)

[映射](..\framework2\products\product_type\product1\tests\framework.yml)

# 运行设置

[1](..\pytest.ini#L5)
[2](..\pytest.ini#L18)
[3](..\pytest.ini#L19)

# 运行

在根目录下运行以下命令(*vs*):
cd .\repo\att\vs\
clear; python -B -m pytest
clear; python -B -m pytest -k 'r72 and i0004'
clear; python -B -m pytest --collect-only

# fixture相关

[开关/定义](..\pytest.ini#L56)(example =)
[开关/parser](..\conftest.py#L213)(def pytest_addoption)

[调用](..\framework2\products\product_type\product1\tests\test_framework2.yml#L5)(9 push example)

# 完整维护（带框架）

[all](..\readme\all.yml)
