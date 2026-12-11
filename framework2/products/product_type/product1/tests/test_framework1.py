import pytest

@pytest.mark.parametrize('a,b,c', [(1, 2, 3), (2, 3, 5)])
def test_py(a, b, c):
    if a == 2:
        pytest.skip("skip when a == 2")
    assert a + b == c
