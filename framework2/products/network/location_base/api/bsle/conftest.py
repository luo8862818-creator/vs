import pytest
import os

@pytest.fixture(scope="package", autouse=False)
def setup_bsle(request):
    # print(os.path.abspath(__file__))

    # 获取当前测试文件所在的目录
    test_file_dir = os.path.dirname(str(request.fspath))
    # 获取 conftest.py 所在的目录
    conftest_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 只有当测试文件在 conftest.py 所在目录或其子目录中时才执行
    if not test_file_dir.startswith(conftest_dir):
        return
