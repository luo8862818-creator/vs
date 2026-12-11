# -*- coding: utf-8 -*-


class WorkflowResult:
    def __init__(self, version_info, device_type_info, ts, bcg_hr, resp_rate,
                 bcg_quality, bcg_hr_status, bcg_hr_gears, bcg_resp_status, bcg_resp_gears):
        self.version_info = version_info
        self.device_type_info = device_type_info
        self.ts = ts
        self.bcg_hr = bcg_hr
        self.resp_rate = resp_rate
        self.bcg_quality = bcg_quality
        self.bcg_hr_status = bcg_hr_status
        self.bcg_hr_gears = bcg_hr_gears
        self.bcg_resp_status = bcg_resp_status
        self.bcg_resp_gears = bcg_resp_gears

    def get_version_info(self):
        return self.version_info

    def get_device_type_info(self):
        return self.device_type_info

    def get_timestamps(self):
        return self.ts

    def get_heart_rate(self):
        return self.bcg_hr

    def get_respiration_rate(self):
        return self.resp_rate

    def get_signal_quality(self):
        return self.bcg_quality

    def get_heart_rate_status(self):
        return self.bcg_hr_status

    def get_heart_rate_gears(self):
        return self.bcg_hr_gears

    def get_respiration_status(self):
        return self.bcg_resp_status

    def get_respiration_gears(self):
        return self.bcg_resp_gears

    def get_data_point_count(self):
        return len(self.ts)

    def __repr__(self):
        lines = [
            f"版本信息: {self.version_info}",
            f"设备类型: {self.device_type_info}",
            f"数据点总数: {len(self.ts)}",
            f"  - 时间戳(ts): {len(self.ts)} 项",
            f"  - 心率(bcg_hr): {len(self.bcg_hr)} 项",
            f"  - 呼吸率(resp_rate): {len(self.resp_rate)} 项",
            f"  - 信号质量(bcg_quality): {len(self.bcg_quality)} 项",
            f"  - 心率状态(bcg_hr_status): {len(self.bcg_hr_status)} 项",
            f"  - 心率档位(bcg_hr_gears): {len(self.bcg_hr_gears)} 项",
            f"  - 呼吸状态(bcg_resp_status): {len(self.bcg_resp_status)} 项",
            f"  - 呼吸档位(bcg_resp_gears): {len(self.bcg_resp_gears)} 项",
        ]
        return "\n".join(lines)