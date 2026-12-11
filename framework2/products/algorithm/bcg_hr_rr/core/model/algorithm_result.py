# -*- coding: utf-8 -*-
import os
from datetime import datetime


class AlgorithmResult:
    def __init__(self, data_list, timestamp_list, data_type="heart_rate"):
        self.data_list = data_list
        self.timestamp_list = timestamp_list
        self.data_type = data_type
        self._save_output_file()

    def get_data(self):
        return self.data_list

    def get_timestamps(self):
        return self.timestamp_list

    def get_data_type(self):
        return self.data_type

    def get_data_point_count(self):
        return len(self.timestamp_list)

    def _save_output_file(self):
        if not self.data_list or not self.timestamp_list:
            return

        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "output")
        os.makedirs(output_dir, exist_ok=True)

        run_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"{run_time}-{self.data_type}_result.txt"
        file_path = os.path.join(output_dir, file_name)

        with open(file_path, "w", encoding="utf-8") as f:
            for ts, data in zip(self.timestamp_list, self.data_list):
                f.write(f"{ts}\t{data}\n")

    def __repr__(self):
        return f"AlgorithmResult(data_type={self.data_type}, count={len(self.timestamp_list)})"

    def to_tuple(self):
        return self.data_list, self.timestamp_list