# 错误码/状态码文件单列，框架性质(业务状态和业务数据分离)
    # 结合PytestYaml，以便yml测试用例中也可引用

class PytestYaml:
    def __init__(self):
        self.SUCCESS = 0 # 业务成功（不代表用例成功）
        self.FAIL = 1 # 通用失败

ec = PytestYaml() # error code极简命名ec (e常用于抛错)
