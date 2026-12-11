# 全局通用, 最底层的工具（比如，供sanmu调用）

import yaml

class Yml:
    def load(self, path):
        with open(path, 'r', encoding='utf-8') as file:
            return yaml.safe_load(file)
        #
    #

yml = Yml()

def mac_from_int(n):
    '''pytest-yaml-sanmu 会把"纯数字、冒号分隔"的字符串(如全数字MAC 48:52:01:00:01:42)
        按60进制(时:分:秒)换算成整数(37998936102); 这里反向还原为冒号分隔字符串。
        仅当各八位组均 < 60 时还原精确; 含字母(0C/0B等)的MAC不会被换算, 无需处理。
        放在最底层(不依赖framework2), 上层框架与下层产品实现都能共用。'''
    parts = []
    while n:
        parts.append(n % 60)
        n //= 60
    parts.reverse()
    return ':'.join('%02d' % p for p in parts)

class Colors:
	RED = '\033[91m'
	GREEN = '\033[92m'
	YELLOW = '\033[93m'
	BLUE = '\033[94m'
	RESET = '\033[0m'
	#
