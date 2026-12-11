import pytest
from pywinauto import Desktop

@pytest.fixture(scope="session", autouse=True)
def env():
    logger.info("Start test session")
    desktop = Desktop(backend="uia")
    if '确保在前台':
        win = desktop.window(title="VMC")
        win.set_focus()

    yield

@pytest.fixture(scope="module", autouse=False)
def env_r25():
    logger.info("Start test module")
    desktop = Desktop(backend="uia")
    win_locate_operate(desktop, "VMC", "auto_id", "QApplication.VMC.QTreeView", 1)

    yield

@pytest.fixture(scope="module", autouse=False)
def env_r26():
    logger.info("Start test module")
    desktop = Desktop(backend="uia")
    win_locate_operate(desktop, "VMC", "auto_id", "QApplication.VMC.QTreeView", 6)

    yield
