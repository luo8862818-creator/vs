
import os
import numpy as np

class DataHandler:
    
    @staticmethod
    def read_bcg_data(path):
        wave, gears = [], []
        if not os.path.exists(path):
            return None, None
        with open(path, "r", encoding="utf-8", errors="replace") as f:    
            for line in f:
                cols = line.strip().split()
                try:
                    wave.append(float(cols[0]))
                    gears.append(int(cols[1]) if len(cols) >= 2 else 1)
                except: continue
            return np.array(wave, dtype=np.float64), np.array(gears, dtype=np.int32)