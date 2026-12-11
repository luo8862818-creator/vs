# <center>WINDWOS 平台蓝牙广播方案</center>

#  1 说明
本协议方案是为了方便通过电脑模拟信标（服装标签/BCG模块）进行自动化测试，主要涉及微信小程序，APP，以及基站网关等兼容此协议。

# 2 不可连接广播
可直接发送携带厂商字段（Manufacturer Specific Data）的不可连接广播，且只能携带厂商字段，只能使用AD TYPE 0xff，几乎不能使用其他AD TYPE。
*注：使用BluetoothLEAdvertisementPublisher API*

# 3 可连接广播
* 发送可连接广播时，理论上有三种方式携带自定义数据：
  * 厂商字段（Manufacturer Specific Data）
  * 使用多个UUID携带数据，UUID不再表示服务ID，而是表示自定义数据，每个16位UUID对应16位数据
  * 使用Service data（0x16）类型的AD携带数据
  由于Windows发送可连接广播时不能设置厂商字段，而传送多个UUID时，WINDOWS会对UUID进行排序，不能可靠传递数据。所以最终只能使用Service data（0x16）类型的AD携带数据。
* 当使用可连接广播时，系统会自动添加180a服务的16位UUID，所以会占用2字节的UUID。加上Service Data中还会重复填写一次16位UUID，所以总长度会占用4字节。我们可以用自定义的16位UUID来作为设备标识。
* 实际测试Windows平台可以发送21字节的Service Data，去掉TYPE和16位UUID后，**实际是18字节长度的自定义数据**。
* example:
    * 16位UUID：0x180A, 0x212F (自定义，可以作为设备ID使用)
    * 数据：0x0102030405060708090A0B0C0D0E0F101112
    * Local Name：'TEST' (0x54455354)
  
在Windows平台中最终发送的数据如下（nRF 抓包）:

 | LENGTH | TYPE  | VALUE                                        |
 | -------| ----- | -------------------------------------------- |
 | 2      |  0x01 | 0x1A                                         |
 | 5      |  0x03 | 0x0A182F21                                   |
 | 21     |  0x16 | 0x2F210102030405060708090A0B0C0D0E0F101112   |
 | 5      |  0x09 | 0x54455354                                   |

*使用GattServiceProvider API或bless包*
