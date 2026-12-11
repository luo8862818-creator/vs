import pytest
from pywinauto import Desktop

@pytest.mark.usefixtures("env_r25")
@pytest.mark.parametrize("after_config", ["返回初始页面", "地图配置"])
def test_save_after_config(after_config):
    desktop = Desktop(backend="uia")
    if 'win > locate > operate':
        win_locate_operate(desktop, "VMC", "title", "新建配置")
        win_locate_operate(desktop, "VMC", "class_name", "QComboBox")
        win_locate_operate(desktop, "VMC", "title", "DEBUG")

        match after_config:
            case "返回初始页面":
                win_locate_operate(desktop, "VMC", "title", after_config)
            case "地图配置":
                win_locate_operate(desktop, "VMC", "auto_id", "QApplication.VMC.QTreeView", 2)

        # assert 存在"提示"窗口
        win_prompt = desktop.window(title="提示", class_name="QMessageBox")
        logger.debug(win_prompt.texts())

        # 改为先assert
        assert win_prompt.exists(), "提示窗口应该存在" 

        '''teardown恢复(存在才需确认)
            x 关闭
            x win_prompt.close()
        '''
        if after_config == "地图配置": 
            win_locate_operate(desktop, "提示", "title", "取消")
            win_locate_operate(desktop, "VMC", "auto_id", "QApplication.VMC.QTreeView", 1)
            win_locate_operate(desktop, "VMC", "title", "返回初始页面")
        win_locate_operate(desktop, "提示", "title", "确认")
