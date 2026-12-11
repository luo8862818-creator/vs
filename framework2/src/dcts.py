import re
import logging
from pydantic import BaseModel

from errcode import ec
import global_var as g1
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def get(step=None):
    """
    按路径批量提取字段值的回调函数。
    
    遍历当前项的数据集合 `g1.item.data`（字典列表），对每个数据字典按指定
    路径字段提取对应值，并以列表形式返回。若某个字典中不存在该字段，
    对应位置返回 None（由 dict.get 的默认行为决定）。
    
    参数:
        step (dict, 可选): 包含步骤信息的字典，默认为 None。
            若为 None，则通过 s.step() 获取当前步骤。
            期望包含 'args' 键，其值为字典，可能包含:
                - 'path' (str | None): 要提取的字段路径，默认为 None。
                    为 None 时每个元素均返回 None。
    
    返回:
        Result: 成功时返回 f1.result(ec.SUCCESS, [...])，
            其数据字段为列表，元素为 dcts 中每个字典对 path 的取值
            （即 [dct.get(path) for dct in dcts]）。
    
    异常:
        Exception: 捕获并记录日志后重新抛出任何执行过程中出现的异常
            （例如 g1.item.data 不是可迭代的字典列表等）。
    
    副作用:
        无（仅读取 g1.item.data，不修改任何状态）。

    示例:
        假设 g1.item.data 为:
            [{'id': 1, 'name': 'Alice'},
             {'id': 2, 'name': 'Bob'},
             {'id': 3}]
        
        调用 1 —— path='name':
            step = {'args': {'path': 'name'}}
            get(step)
            # 返回: f1.result(ec.SUCCESS, ['Alice', 'Bob', None])
            # 说明: 第三个字典无 'name' 字段，对应位置为 None。
        
        调用 2 —— path='id':
            step = {'args': {'path': 'id'}}
            get(step)
            # 返回: f1.result(ec.SUCCESS, [1, 2, 3])
        
        调用 3 —— 未指定 path（默认 None）:
            step = {'args': {}}
            get(step)
            # 返回: f1.result(ec.SUCCESS, [None, None, None])
            # 说明: dct.get(None) 对每个字典均返回 None。        
    """    
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    path = args.get('path', None)
    dcts = g1.item.data

    try:
        return f1.result(ec.SUCCESS, [dct.get(path) for dct in dcts])
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #

MODE_FUZZY = 'fuzzy' # 模糊匹配(子串)
MODE_REGEX = 'regex' # 正则匹配(re.search)
MODE_EXACT = 'exact' # 精确匹配(原语义)
MODE_AUTO = 'auto' # 自动(默认): 值带正则意图则按 regex, 否则按 fuzzy
_REGEX_HINT = re.compile(r'\.\*|\\|\^|\$') # 正则意图信号: .* / 转义符 / 行首行尾锚点
def _looks_like_regex(value):
    """
    判断期望值是否"看起来是想写正则"(仅对字符串有意义)。

    命中信号: .*、反斜杠、^、$。纯子串(如 MAC 前缀 '48:52'、字段名 'mac')不含这些字符,
    判为 False, 仍走子串匹配。

    刻意**不**把 [ ] 计入信号: 字面值 'value: [ERROR]' 会被当成字符类(命中含 E/R/O/R
    任一字符的一切), 从"不命中"变成"命中一堆无关数据", 更难排查。字符类请显式写 mode: regex。
    """
    if not isinstance(value, str): return False
    #
    return bool(_REGEX_HINT.search(value))
    #
def _match(v, value, mode, ignore_case, pattern=None):
    """
    判断单个字段值是否命中期望值(供 filter 复用, 不对外暴露为 step)。

    参数:
        v: 字段值(来自 dct.get(key)), 可能是 str/int/float/bool/None/list/dict。
        value: 期望值(来自 args['value'])，一般是 str。
        mode (str): 'fuzzy' | 'regex' | 'exact'（'auto' 由 filter 提前解析为 fuzzy/regex，不会传到这里）。
        ignore_case (bool): 是否忽略大小写(仅对字符串比较/正则生效)。
        pattern (re.Pattern | None): mode='regex' 时传入的预编译正则。

    返回:
        bool: 命中为 True。

    说明:
        - 期望值为字符串: 按字符串比较, fuzzy 为子串、exact 为全等, 大小写可选。
        - 期望值非字符串(数字/布尔等): 按等值比较, 避免 '1' 模糊命中 10/21 这类值
          （yml 里 value: 1 即命中 result:1, 不会命中 result:10）。
        - 字段值为 None 时一律不命中(缺字段/空值不当作空字符串处理)。
    """
    if v is None: return False
    #

    # 正则: 字段值统一转成字符串后匹配(与 mqtt.py 的 filter 语义保持一致)
    if mode == MODE_REGEX:
        return bool(pattern.search(str(v)))
    #

    if isinstance(value, str):
        field = str(v)
        if mode == MODE_EXACT:
            return (field.lower() == value.lower()) if ignore_case else (field == value)
        # fuzzy
        return (value.lower() in field.lower()) if ignore_case else (value in field)
    #

    # 布尔: 只认同为布尔, 不做跨类型等同(Python 里 1 == True, 会误命中 result:1)
    if isinstance(v, bool) or isinstance(value, bool):
        return v is value
    #

    # 非字符串期望值: 等值(含跨类型同形, 如 1 <-> '1')
    return (v == value) or (str(v) == str(value))
    #
def filter(step=None):
    """
    从 dict 列表中提取匹配指定字段值的成员, 形成新的列表。

    默认自动匹配（auto）：value 不含正则信号时按子串匹配(大小写不敏感), 比原精确匹配通用
    —— 一条用例既可写完整 MAC, 也可只写前缀(如 '48:52'); 值里写了 .* / ^ / $ / \\ 时自动按正则。
    需要强制语义时用 mode 指定 fuzzy/regex/exact。

    参数:
        step (dict, 可选): 包含步骤信息的字典, 默认为 None。
            若为 None, 则通过 s.step() 获取当前步骤。其 'args' 可包含:
                - key (str | None): 要比较的字段名, 默认为 None(此时均取 None, 不命中)。
                - value (str | int | float | bool | None): 期望值, 默认为 None。
                - mode (str): 匹配方式, 默认 'auto'。
                    'auto'(默认): 按 value 形态自动选择——含 .* / ^ / $ / \\ 时按 regex,
                        否则按 fuzzy; 非字符串 value 仍走等值比较, 所以不会改变
                        value: 1 这类数值语义。字符类([..])不算信号, 需要时显式写 'regex'。
                    'fuzzy': 强制子串匹配(字符串型期望值), 如 '48:52' 命中 '48:52:01:00:01:42'。
                    'regex': 强制正则匹配(re.search), 如 '48:5[0-9].*' 命中整串 MAC。
                    'exact': 全等匹配(原语义)。
                - ignore_case (bool): 是否忽略大小写, 默认 True(仅对字符串/正则生效)。

    返回:
        Result: f1.result(data=[...]), 命中成员组成的新列表。
            当 g1.item.data 不是 list 时原样返回(无需处理)。

    异常:
        Exception: 捕获并记录日志后重新抛出。mode='regex'(或 'auto' 解析为 regex) 且
            正则非法时抛出 re.error(拼写错误直接暴露, 不做静默降级)。

    示例:
        假设 g1.item.data 为:
            [{'bsmac': '48:52:01:00:01:42', 'result': 1},
             {'bsmac': 'C4:D1:0A:00:00:0B', 'result': 0}]

        调用 1 —— 自动(默认, 无正则信号 -> 子串):
            step = {'args': {'key': 'bsmac', 'value': '48:52'}}
            # 返回: [{'bsmac': '48:52:01:00:01:42', 'result': 1}]

        调用 2 —— 正则:
            step = {'args': {'key': 'bsmac', 'value': '^(48:52|C4:D1)', 'mode': 'regex'}}
            # 返回: 两条均命中

        调用 3 —— 精确:
            step = {'args': {'key': 'bsmac', 'value': '48:52:01:00:01:42', 'mode': 'exact'}}
            # 返回: 仅第一条

        调用 4 —— 非字符串期望值:
            step = {'args': {'key': 'result', 'value': 1}}
            # 返回: 仅第一条(result:1), 不会命中 result:10/result:21

        调用 5 —— 自动(显式):
            step = {'args': {'key': 'bsmac', 'value': '.*48:52.*', 'mode': 'auto'}}
            # 返回: 第一条(识别为含 .* 的正则; 不写 mode 也是同样结果)
    """

    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    key = args.get('key', None)
    value = args.get('value', None)
    mode = args.get('mode', MODE_AUTO)
    ignore_case = args.get('ignore_case', True)
    dcts = g1.item.data

    try:
        if mode not in (MODE_FUZZY, MODE_REGEX, MODE_EXACT, MODE_AUTO):
            raise ValueError(f"unknown mode: {mode}, expect one of {MODE_FUZZY}/{MODE_REGEX}/{MODE_EXACT}/{MODE_AUTO}")
        #

        if mode == MODE_AUTO: # 自动(默认): 仅当 value 带正则意图时才按正则, 否则按子串
            mode = MODE_REGEX if _looks_like_regex(value) else MODE_FUZZY
        #

        pattern = None
        if mode == MODE_REGEX: # 编译一次, 循环内复用; 非法正则在此抛出 re.error
            pattern = re.compile(str(value), re.IGNORECASE if ignore_case else 0)
        #

        if isinstance(dcts, list):
            data = [dct for dct in dcts if _match(dct.get(key, None), value, mode, ignore_case, pattern)]
        else:
            data = dcts # 无需处理

        return f1.result(data=data)
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
