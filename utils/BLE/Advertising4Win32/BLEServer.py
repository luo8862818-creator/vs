"""
Example for a BLE 4.0 Server
"""
import sys
import logging
import asyncio
import threading
import signal
import ctypes

from typing import Any, Union

from bless import (  # type: ignore
    BlessServer,
    BlessGATTCharacteristic,
    GATTCharacteristicProperties,
    GATTAttributePermissions,
)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(name=__name__)

# NOTE: Some systems require different synchronization methods.
trigger: Union[asyncio.Event, threading.Event]
if sys.platform in ["darwin", "win32"]:
    trigger = threading.Event()
else:
    trigger = asyncio.Event()

def require_admin_privileges():
    """
    检查并请求管理员权限
    """
    try:
        # 检查当前是否具有管理员权限
        if ctypes.windll.shell32.IsUserAnAdmin():
            print("已具有管理员权限")
            return True
        else:
            print("请求管理员权限...")
            # 重新以管理员权限启动程序
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, " ".join(sys.argv), None, 1
            )
            # sys.exit(0)
            return True
    except Exception as e:
        print(f"请求管理员权限时出错: {e}")
        return False

def read_request(characteristic: BlessGATTCharacteristic, **kwargs) -> bytearray:
    logger.debug(f"Reading {characteristic.value}")
    return characteristic.value


def write_request(characteristic: BlessGATTCharacteristic, value: Any, **kwargs):
    characteristic.value = value
    logger.debug(f"Char value set to {characteristic.value}")
    if characteristic.value == b"\x0f":
        logger.debug("NICE")
        trigger.set()


async def run(loop):
    trigger.clear()
    # Instantiate the server
    my_service_name = "Test Service"
    server = BlessServer(name=my_service_name, name_overwrite=True, loop=loop)
    server.read_request_func = read_request
    server.write_request_func = write_request
    data = '0102030405060708090A0B0C20AA0D0E'
    my_service_uuid = "0000212f-0000-1000-8000-00805f9b34fb"
    await server.add_new_service(my_service_uuid)
    # Add a Characteristic to the service
    my_char_uuid = "51FF12BB-3ED8-46E5-B4F9-D64E2FEC021B"
    char_flags = (GATTCharacteristicProperties.read
                  | GATTCharacteristicProperties.write
                  | GATTCharacteristicProperties.indicate)
    permissions = GATTAttributePermissions.readable | GATTAttributePermissions.writeable

    await server.add_new_characteristic(my_service_uuid, my_char_uuid,
                                        char_flags, None, permissions)

    logger.debug(server.get_characteristic(my_char_uuid))
    await server.start(service_data=data)
    logger.debug("Advertising")
    logger.info(
        f"Write '0xF' to the advertised characteristic: {my_char_uuid}")

    if trigger.__module__ == "threading":
        trigger.wait(timeout=30)
        if not trigger.is_set():
            logger.info("Timeout waiting for trigger")
    else:
        await trigger.wait()

    await asyncio.sleep(1)
    logger.debug("Updating")
    server.get_characteristic(my_char_uuid)
    server.update_value(my_service_uuid, "51FF12BB-3ED8-46E5-B4F9-D64E2FEC021B")
    await asyncio.sleep(1)
    await server.stop()


def exit(signum, frame):
    print("control c")
    trigger.set()


if __name__ == "__main__":
    require_admin_privileges()
    loop = asyncio.get_event_loop()
    loop.run_until_complete(run(loop))
