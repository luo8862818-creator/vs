* 安装bless
    * 由于bless库对于多个蓝牙适配器选择有问题，以及为了支持发送Service Data，更新了bless库的代码，需下载bless后手动安装（Automated_testing/package/bless）
    pip install ./bless bless   (./bless对应为本地bless目录)
    * 手动安装pysetupdi
    git clone https://github.com/gwangyi/pysetupdi.git
    python setup.py install (手动安装pysetupdi)
* 更改广播名
    windows系统中是通过更改注册表实现的，所以更改广播名的程序执行后（才修改了注册表），需要重启windows系统才能生效。如果是额外的蓝牙适配器，可能可以直接修改设备名称。

* 广播厂商自定义数据
   只能发送厂商自定义数据，不能发送其他ad type，local_name/flags等都不能设置，如果设置，系统调用时会返回参数错误。因此也只能发送不可连接广播。
   https://learn.microsoft.com/zh-cn/windows/uwp/devices-sensors/ble-beacon
   参考示例代码：AdvSmall.py

* 发送Service Data
    参考示例代码：ServiceData.py (使用GattServiceProvider)
    或 BLEServer.py (使用bless，有修改)

* 扫描广播数据
    参考示例代码：client.py (使用bleak)
 
*安装winRT需要每个模块独立用pip安装*
