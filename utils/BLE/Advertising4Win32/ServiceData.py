import asyncio
import datetime
from winrt.windows.devices.bluetooth import BluetoothLEDevice
from winrt.windows.devices.bluetooth.advertisement import BluetoothLEAdvertisementPublisher, BluetoothLEAdvertisement,  BluetoothLEAdvertisementType, BluetoothLEAdvertisementPublisherStatus, BluetoothLEManufacturerData
from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProvider, GattServiceProviderAdvertisingParameters, GattLocalCharacteristicParameters, GattLocalCharacteristic, GattProtectionLevel
from winrt.windows.storage.streams import DataWriter, DataReader, Buffer, InputStreamOptions
import winrt.windows.foundation as foundation
import uuid


class BLEBroadcast:

    def __init__(self):
        self.service_provider = None
        self.characteristic = None
        self.publisher = None
        # self.service_uuid = uuid.UUID('0000ffff-0000-1000-8000-00805f9b34fb')
        # self.service_uuid = uuid.UUID('1231212f-0000-1000-8000-00805f9b34fb')
        # self.service_uuid = uuid.UUID('0000212f-0000-1000-8000-00805f9b34fb')
        self.characteristic_uuid = uuid.UUID(
            '0000fffe-0000-1000-8000-00805f9b34fb')

    async def initialize(self, service_uuid: str, data: bytes):
        """初始化BLE服务"""
        print("初始化BLE服务...")

        # 创建GATT服务提供者
        self.service_uuid = uuid.UUID(service_uuid)
        result = await GattServiceProvider.create_async(self.service_uuid)
        if result.error.value != 0:
            raise Exception(f"创建服务失败: {result.error}")

        self.service_provider = result.service_provider

        # 配置服务广告参数
        self.advertising_parameters = GattServiceProviderAdvertisingParameters()
        self.advertising_parameters.is_connectable = True
        self. advertising_parameters.is_discoverable = True
        if data is not None:
            value_writer = DataWriter()
            value_writer.write_bytes(data)
            self.advertising_parameters.service_data = value_writer.detach_buffer()

        # 创建特征值参数
        characteristic_parameters = GattLocalCharacteristicParameters()
        characteristic_properties = 0
        characteristic_properties |= 2  # Read
        characteristic_parameters.characteristic_properties = characteristic_properties
        characteristic_parameters.write_protection_level = GattProtectionLevel.PLAIN
        characteristic_parameters.user_description = "Test Characteristic"

        # 创建特征值
        characteristic_result = await self.service_provider.service.create_characteristic_async(
            self.characteristic_uuid, characteristic_parameters)

        if characteristic_result.error.value != 0:
            raise Exception(f"创建特征值失败: {characteristic_result.error}")

        self.characteristic = characteristic_result.characteristic

        # 设置读取请求处理
        self.characteristic.add_read_requested(self.on_read_requested)

        self.service_provider.start_advertising_with_parameters(
            self.advertising_parameters)

        print("GATT服务创建成功")

    async def update_service_data(self, data: bytes):
        """更新服务数据"""
        if self.service_provider:
            if data is not None:
                value_writer = DataWriter()
                value_writer.write_bytes(data)
                self.advertising_parameters.service_data = value_writer.detach_buffer()

            self.service_provider.update_advertising_parameters(self.advertising_parameters)
            print("服务数据已更新") 


    def on_read_requested(self, sender, args):
        """处理特征值读取请求"""
        print("收到读取请求")

        # 使用异步方法处理请求
        async def process_request():
            deferral = args.get_deferral()

            try:
                # 获取请求对象
                request = await args.get_request_async()

                # 创建响应数据
                writer = DataWriter()
                current_time = datetime.datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S")
                writer.write_string(current_time)

                # 设置响应值
                request.respond_with_value(writer.detach_buffer())

                print(f"已响应读取请求: {current_time}")
            except Exception as e:
                print(f"处理读取请求时出错: {e}")
            finally:
                deferral.complete()

        # 运行异步处理
        asyncio.create_task(process_request())

    async def stop(self):
        """停止广播和服务"""
        if self.publisher:
            self.publisher.stop()
            print("广播已停止")

        if self.service_provider:
            try:
                self.service_provider.stop_advertising()
                print("服务广告已停止")
            except Exception as e:
                print(f"停止服务广告时出错: {e}")


async def main():
    # uuid = '1231212f-0000-1000-8000-00805f9b34fb'
    uuid = '0000212f-0000-1000-8000-00805f9b34fb'
    data = bytes.fromhex('0102030405060708090A0B0C0D0E0F101112')
    ble = BLEBroadcast()

    try:
        await ble.initialize(uuid, data)

        # 保持运行，直到用户按下Enter
        print("按Enter键更新广播数据...")
        input()
        data = bytes.fromhex('0A0A030405060708090A0B0C0D0E0F101112')
        await ble.update_service_data(data)
        # 保持运行，直到用户按下Enter
        print("按Enter键停止广播并退出...")
        input()

    except Exception as e:
        print(f"发生错误: {e}")
        raise
    finally:
        await ble.stop()

if __name__ == "__main__":
    asyncio.run(main())
