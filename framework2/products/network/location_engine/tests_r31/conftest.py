import pytest

@pytest.fixture(scope="session", autouse=True)
def env_setup_s():
    '''
    r31是安装本身的测试, 不需要 env_setup_s
        这里设置同名fixture, 避免执行真正的 env_setup_s
            即使scope="function", autouse=False, 且未显示调用，这里也会执行
    '''
    pass
