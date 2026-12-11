import asyncio
from bleak import BleakClient, BleakScanner
import statistics

class BLETester:
    def __init__(self, device_config):
        self.device_config = device_config
        self.client = None
        self._reset_notification_state()

    async def connect(self):
        """连接设备并启用通知"""
        self.client = BleakClient(self.device_config["address"])
        await self.client.connect()
        await self.client.start_notify(
            self.device_config["notify_uuid"],
            self._notification_handler
        )
        return self.client.is_connected

    async def disconnect(self):
        """断开连接"""
        if self.client and self.client.is_connected:
            await self.client.disconnect()

    def _reset_notification_state(self):
        self.notification_received = asyncio.Event()
        self.last_notification_data = None

    def _notification_handler(self, sender, data):
        self.last_notification_data = data.hex()
        self.notification_received.set()

    async def send_command(self, command_hex):
        """发送指令"""
        self._reset_notification_state()
        try:
            await self.client.write_gatt_char(
                self.device_config["write_uuid"],
                bytes.fromhex(command_hex),
                response=True
            )
            return True
        except Exception:
            return False

    async def verify_response(self, expected_response, timeout=3.0):
        """验证响应"""
        try:
            await asyncio.wait_for(
                self.notification_received.wait(),
                timeout=timeout
            )
            return (
                self.last_notification_data == expected_response,
                self.last_notification_data
            )
        except asyncio.TimeoutError:
            return False, None
        
    async def scan_rssi(self, scan_duration=5.0):
        """扫描设备并返回RSSI统计信息"""
        rssi_values = []
        
        def detection_callback(device, _):
            if device.address.lower() == self.device_config["address"].lower():
                rssi_values.append(device.rssi)
        
        scanner = BleakScanner(detection_callback)
        await scanner.start()
        await asyncio.sleep(scan_duration)
        await scanner.stop()
        
        if not rssi_values:
            return None
        
        return {
            "average": statistics.mean(rssi_values),
            "min": min(rssi_values),
            "max": max(rssi_values),
            "count": len(rssi_values),
            "values": rssi_values
        }