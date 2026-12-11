import logging
import pytest
from utils import sanmu as sm
from utils.sanmu import step as s

logger = logging.getLogger(__name__)

# pytest.ini参数（如开关）
def pytest_addoption(parser):
    parser.addini( # push
        'push',
        '是否启用 framework2 push 操作（与 request.param 的 run/skip 开关取 OR 关系）',
        type='bool',
        default=True
    )
    parser.addini( # pull
        'pull',
        '是否启用 framework2 pull 操作（与 request.param 的 run/skip 开关取 OR 关系）',
        type='bool',
        default=True
    )
	#

@pytest.fixture(scope="session", autouse=True)
def push(request):
    if sm.fixture.run(request, 'push'):
        debug = sm.fixture.debug(request)
        s.exec(step={'name': 'git::push', 'args': {'debug': debug}})
    #

@pytest.fixture(scope="session", autouse=True)
def pull(request, push): # pull前确保已push
    if sm.fixture.run(request, 'pull'):
        debug = sm.fixture.debug(request)
        s.exec(step={'name': 'common::ssh', 'args': {'step': 'git::pull', 'debug': debug}})
    #
