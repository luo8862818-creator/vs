import pytest
import time
from pywinauto import Desktop

@pytest.mark.usefixtures("env_r26")
@pytest.mark.parametrize("device_model", ["HQ-LS01-01", "HQ-LS01-02", "VS-PB21-01", "HQ-LS03-02", "HQ-PG31-01", "VS-PG31-06"])
def test_set_mqtt_by_model(device_model):
    desktop = Desktop(backend="uia")

    if not '等待上线':
        time.sleep(18)

    while True:
        win_locate_operate_by_dict(desktop, {"win_title":"VMC", "by":"title", "value":"48:51:ab:05:00:16", "found_index":0, "operate_type":"click_right"})
        win_locate_operate(desktop, "VMC1", "title_re", ".*修改设备型号.*")
        win = desktop.window(title="VMC")
        obj = obj_get_by_dict(win, {"by":"window_text", "value":"警告"})
        if obj is not None: # 如果弹出不在线警告窗口, 则直接关闭窗口，过会儿再试
            obj.close()
            time.sleep(2)
        else:
            break # 如果没弹出，则继续往下

    win_locate_operate(desktop, "选择目标型号", "class_name", "QComboBox")
    win_locate_operate(desktop, "选择目标型号", "title", device_model)
    win_locate_operate(desktop, "选择目标型号", "title", "确认")
