import pytest
import logging
from utils import sanmu as sm
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

# 下级同名fixture
@pytest.fixture(scope="session", autouse=True)
def example(request):
    '''
    示例
    # yml传参
    # step方式的调用示例(相对item方式)
    '''
    if sm.fixture.run(request, 'example'):
        debug = sm.fixture.debug(request)
        s.exec(step={'name': 'product1.src.example::example', 'args': {'desc': 'fixture', 'a': 2, 'b': 1, 'debug': debug}})
    #
