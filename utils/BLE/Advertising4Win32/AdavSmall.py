import winrt.windows.devices.bluetooth.advertisement as ble_adv
import winrt.windows.storage.streams as streams
import asyncio
import sys
import traceback


def create_advertisement_safely(advertisement, data):
    try:
        # advertisement.flags = ble_adv.BluetoothLEAdvertisementFlags.GENERAL_DISCOVERABLE_MODE

        # 确保使用正确的数据类型
        # advertisement.local_name = "MyDevice"  # 不可设置

        # 添加制造商数据 - 确保公司ID和数据格式正确
        manufacturer_data = ble_adv.BluetoothLEManufacturerData()
        manufacturer_data.company_id = 0xFFFE  # 必须是有效的16位无符号整数

        # 创建数据写入器
        data_writer = streams.DataWriter()

        # 确保写入的数据是有效的字节数组
        if isinstance(data,str):
            data = bytes.fromhex(data)
        if isinstance(data,bytes):
            data_writer.write_bytes(data)
            manufacturer_data.data = data_writer.detach_buffer()
            advertisement.manufacturer_data.append(manufacturer_data)



        # return advertisement
    except Exception as e:
        print(f"创建广播数据时出错: {e}")
        # return None


def validate_advertisement(advertisement):
    try:
        # 检查本地名称
        if advertisement.local_name:
            print(f"本地名称: {advertisement.local_name}")

        # 检查制造商数据
        if advertisement.manufacturer_data.size > 0:
            print(f"制造商数据条数: {advertisement.manufacturer_data.size}")
            for i in range(advertisement.manufacturer_data.size):
                data = advertisement.manufacturer_data.get_at(i)
                print(f"公司ID: {data.company_id}, 数据长度: {data.data.length}")

        # 检查服务UUID
        if advertisement.service_uuids.size > 0:
            print(f"服务UUID数量: {advertisement.service_uuids.size}")

        return True
    except Exception as e:
        print(f"验证广播数据时出错: {e}")
        return False


async def safe_advertising(data):
    try:
        publisher = ble_adv.BluetoothLEAdvertisementPublisher()
        publisher.is_anonymous = False
        # publisher.use_extended_advertisement = True
        advertisement = publisher.advertisement
        create_advertisement_safely(advertisement,data)


        if not advertisement:
            print("无法创建广播数据")
            return False

        if not validate_advertisement(advertisement):
            print("广播数据验证失败")
            return False

        # publisher.advertisement = advertisement

        # 设置状态改变事件处理
        def status_changed(sender, args):
            print(f"状态: {args.status}, 错误: {args.error}")
            # if args.error != ble_adv.BluetoothLEAdvertisementPublisherError.NONE:
            #     print(f"详细错误: {args.error}")

        publisher.add_status_changed(status_changed)

        # 尝试启动广播
        print("尝试启动广播...")
        publisher.start()

        # 等待一段时间
        # await asyncio.sleep(30)

        # 保持运行，直到用户按下Enter
        print("按Enter键停止广播并退出...")
        input()

        # 停止广播
        publisher.stop()
        print("广播已停止")

        return True

    except Exception as e:
        print(f"广播过程中发生错误: {e}")
        print("详细堆栈跟踪:")
        traceback.print_exc()
        return False

# 运行安全的广播示例
if __name__ == "__main__":
    data = '0102030405060708090A0B0C20AA0D0E'
    success = asyncio.run(safe_advertising(data))
    if not success:
        sys.exit(1)
