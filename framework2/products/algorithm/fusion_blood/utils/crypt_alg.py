from ctypes import *

class CryptAlg(object):
    def __init__(self, dll_path):
        self.m_dll = cdll.LoadLibrary(dll_path)
        self.m_dll.decryptBufferApi.argtypes = [POINTER(c_uint8), c_int]

    def decrypt(self, data):
        c_data = (c_uint8 * len(data))(*data)
        self.m_dll.decryptBufferApi(c_data, len(data)) 
        return [int(val) for val in c_data]
        
        