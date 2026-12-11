# 框架钩子，可挂接下层配置参数

if '~': # network
    # 独立框架部分
    # from utils import common as u
    # cfg = u.yml.load('./framework2/config.yml')

    # 挂接
    from .products.network import global_var as g
    cfg = g.cfg
    q = g.q
    #
if '~': # cmds
    def cmds_get(args):
        # cmds = ['pwd', 'ls']
        cmds = g.cmds_get(args)

        return cmds
    #
