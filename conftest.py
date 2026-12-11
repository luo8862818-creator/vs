'''
# 放顶层目录
    # 下级目录中的测试用例可以使用
    # 不放顶层tests中
'''
import os
import ast
import re
import yaml
import pytest
import shutil
import logging
from pathlib import Path
from pydantic import BaseModel
from deepmerge import always_merger
from pytest_yaml.file import MySafeLoader

import global_var as g
from utils import framework1 as f1, sanmu as sm, common as u
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def _evaluate_math_expression(value):
    if not isinstance(value, str):
        return value

    expr = value.strip()
    if not expr:
        return value

    try:
        node = ast.parse(expr, mode='eval')
    except SyntaxError:
        return value

    def _safe_eval(node):
        if isinstance(node, ast.Expression):
            return _safe_eval(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError(f'unsupported constant: {node.value!r}')

        if isinstance(node, ast.BinOp):
            left = _safe_eval(node.left)
            right = _safe_eval(node.right)
            match node.op:
                case ast.Add():
                    return left + right
                case ast.Sub():
                    return left - right
                case ast.Mult():
                    return left * right
                case ast.Div():
                    return left / right
                case ast.FloorDiv():
                    return left // right
                case ast.Mod():
                    return left % right
                case ast.Pow():
                    return left ** right
            raise ValueError(f'unsupported operator: {node.op}')

        if isinstance(node, ast.UnaryOp):
            operand = _safe_eval(node.operand)
            match node.op:
                case ast.UAdd():
                    return +operand
                case ast.USub():
                    return -operand
            raise ValueError(f'unsupported unary operator: {node.op}')

        if isinstance(node, ast.Tuple):
            return tuple(_safe_eval(elt) for elt in node.elts)

        raise ValueError(f'unsupported expression type: {type(node).__name__}')

    try:
        result = _safe_eval(node)
    except Exception:
        return value

    return result
    #

if '~': # 还原整数化的MAC
    _MAC_SEGMENT = r'[0-9]{1,2}'
    _MAC_PATTERN = re.compile(rf'{_MAC_SEGMENT}(?::{_MAC_SEGMENT}){{0,5}}') # 冒号串形态: 1~6段(完整MAC或MAC前缀), 如 48:52:01:00:01:42 / 48:52
    _MAC_FULL_SEGMENTS = 6 # 完整MAC段数
    _MAC_MIN_SEGMENTS = 2 # 少于2段不视为MAC: 1段无法与 timeout/port/value 等普通数字区分
    # 参数名特征: 只有带这些词才允许还原"MAC前缀"(2~5段), 普通数字参数名(port/timeout/count/level...)不会命中
    _MAC_KEY_HINT = re.compile(r'mac|filter|prefix|sn|addr|tag', re.I)
    def _mac_from_int(n):
        '''还原整数并返回(冒号串, 段数); 非正整数不处理(0 还原为空串)'''
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            return '', 0
        restored = u.mac_from_int(n)
        return restored, restored.count(':') + 1
        #
    def _restore_mac_ints(obj, key=None):
        '''框架上层兜底: pytest-yaml-sanmu 会把"纯数字、冒号分隔"的字符串(如全数字MAC 48:52:01:00:01:42)
            按60进制(时:分:秒)换算成整数(如37998936102)。这里在 step 入口统一还原为冒号字符串。
            - 完整6段MAC: 按形态直接还原(与旧行为一致);
            - MAC前缀(如 48:52, 2~5段): 仅当参数名带MAC特征(filter/prefix/xxxMAC等)时还原,
            因为整数本身无法区分"48:52的60进制编码2932"与"port 1883/2932"这类普通数字,
            不做参数名限定会把 port: 1883 还原成'31:23'。
            注意: 还原为两位八位组的规范形式, 且插件换算时已丢失前导0段(如 00:48:52... 会还原成5段)。'''
        if isinstance(obj, dict):
            return {k: _restore_mac_ints(v, key=k) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)): # 列表继承父级key(如 beaconMAC: [...] / filter: [...])
            vals = [_restore_mac_ints(v, key=key) for v in obj]
            return vals if isinstance(obj, list) else tuple(vals)
        if isinstance(obj, int):
            restored, segments = _mac_from_int(obj)
            if segments >= _MAC_MIN_SEGMENTS and _MAC_PATTERN.fullmatch(restored):
                if segments == _MAC_FULL_SEGMENTS or (key is not None and _MAC_KEY_HINT.search(str(key))):
                    return restored
                #
            #
        return obj
        #

def _fix_args_math_expressions(obj):
    if isinstance(obj, dict):
        return {key: _fix_args_math_expressions(val) for key, val in obj.items()}
    if isinstance(obj, list):
        return [_fix_args_math_expressions(val) for val in obj]
    if isinstance(obj, tuple):
        return tuple(_fix_args_math_expressions(val) for val in obj)
    if isinstance(obj, str):
        # 只处理包含运算符的字符串表达式
        if any(op in obj for op in ['+', '-', '*', '/', '//', '%', '**']):
            return _evaluate_math_expression(obj)
        return obj
    return obj
    #

@pytest.hookimpl(tryfirst=True, hookwrapper=False)
def pytest_yaml_run_step(item):
    class Args(BaseModel):
        pass

    g.item = item
    debug_prev = None
    try:
        if '~': # step参数
            step = s.step()
            name = step['name']
            args = step['args']

            if '~': # args检查或修正
                if '~': # 与缺省合并
                    # 获取缺省
                    args_default = {} # 确保初始化
                    for i in [item for sublist in (u.yml.load('./steps.yml')).values() for item in sublist]:
                        if name in i:
                            args_default = i[name]
                            break

                    # args有,则替换缺省
                    args = always_merger.merge(args_default, args)

                    # update item
                    def get_nested_value_by_key_then_mod(dct, key, value, debug=False):
                        result = False


                        def recursive_search(dct, debug=False):
                            nonlocal result
                            for k, v in dct.items(): # 平级逐个找
                                if k == key: # 找到了
                                    dct[k] = value
                                    result = True
                                    break
                                else: # 继续往下级找
                                    if isinstance(v, dict): recursive_search(v, debug=debug)


                        recursive_search(dct, debug=debug)
                        return result
                        #
                    get_nested_value_by_key_then_mod(step, name, args)
                    #
                if '~': # 数学表达式, 如'timeout: 60 * 2'
                    args = _fix_args_math_expressions(args)
                    if hasattr(item, 'current_step') and isinstance(item.current_step, dict):
                        item.current_step = {name: args}
                    #
                if '~': # 数字化MAC还原(框架上层兜底, 所有step统一入口)
                    args = _restore_mac_ints(args)
                    if hasattr(item, 'current_step') and isinstance(item.current_step, dict):
                        item.current_step = {name: args}
                    #
            #
        if '~': # step执行
            if name in ['comment']: # comment step, 仅注释用
                return True
            if f1.bool_flag(args.get('skip', False)) or not f1.bool_flag(args.get('run', True)): # step裁剪开关(过程裁剪)
                return True
                #
            if f1.bool_flag(args.get('debug', False)):  # step级debug开关
                debug_prev = f1.log.level_set(logging.DEBUG)

            s.exec() # 无step,则默认g.item
            #
        if '~': # step结果
            if 'expected' in args:
                expected = args['expected']

                expecteds = []
                if not isinstance(expected, list): 
                    expecteds.append(expected)
                else:
                    expecteds = expected

                data = getattr(item, 'data', None) # 断言只读（可能多个断言/多个检查）, 不del: 后续step仍可链式使用本step产出的data
                for e in expecteds:
                    operator = e.get('operator', None)
                    value = e.get('value', None)

                    match operator: 
                        # 比较
                        case '>' | 'gt': # 知识点
                            condition = data > value # condition
                        case '>=' | 'ge':
                            condition = data >= value
                        case '<' | 'lt':
                            condition = data < value
                        case '<=' | 'le':
                            condition = data <= value
                        case '==' | 'eq':
                            condition = data == value
                        case '!=' | 'ne':
                            condition = data != value

                        # 成员
                        case 'in':
                            condition = value in data
                        case 'not in':
                            condition = value not in data

                        # 身份
                        case 'is':
                            condition = data is value
                        case 'is not':
                            condition = data is not value

                        case _:
                            logger.error(f"unknown operator: {operator}")
                            raise ValueError(f"unknown operator: {operator}")
                        #

                    logger.debug(f'{u.Colors.YELLOW}assert{u.Colors.RESET}: {data} {operator} {value}, result: {condition}') # 控制台日志part1: 这样输出，直接些（可读性好些）

                    msg = f'step({name}, {args}) failed, result: {data}'
                    assert condition, msg # 控制台日志part2: 这样，控制台输出可读性好些
                # 
            #

        return True
        #
    except Exception:
        '''
        抛出 pytest.fail.Exception(实际上是 Failed 异常)
        会包装原始错误，丢失原始异常类型和堆栈信息
        错误信息变成:step error: {原始错误信息}
        Pytest 会将其标记为测试失败，而不是未处理的异常
        '''
        # pytest.fail(f'step error: {e}')

        '''
        使用 raise(不带参数)而不是 raise e,这样可以保留完整的异常上下文

        抛出原始异常对象，保持原来的异常类型（如 AssertionError、ValueError 等）
        保留完整的堆栈信息和异常链
        Pytest 会将其视为未处理的异常，但通常也会标记为失败
        '''
        raise 
        #
    finally:
        if debug_prev is not None:
            f1.log.level_restore(debug_prev)
        #
    #

if '~': # 笛卡尔组合收敛（全量空间>特定组合）
    HERE = Path(__file__).parent
    # combos 里「组名.键」形式的引用，如 topic_s.1 / payload.tag.1（支持多级嵌套）
    _COMBO_REF = re.compile(r'^(?P<group>[^.]+)\.(?P<path>.+)$')
    def _ref_path(loader, ref):
        '''
        把 YAML 里的相对引用解析成绝对路径：
        1. 绝对路径 → 原样使用
        2. 相对路径 → 相对「当前正在解析的 yml 文件」所在目录（与 !include 的行为一致）
        3. 拿不到当前 yml 的实际路径时 → 回退到本 conftest.py 所在目录
        '''
        p = Path(ref)
        if p.is_absolute():
            return p

        src = getattr(loader, 'name', None)
        if src:
            try:
                src_path = Path(src)
            except (TypeError, ValueError):
                src_path = None
            #
            # 用 yaml.load_all 传字符串时，loader.name 是 '<unicode string>' 这类伪路径，
            # is_file() 为 False，自然回退到 HERE
            if src_path is not None and src_path.is_file():
                return src_path.parent / p
            #
        #
        return HERE / p
        #
    def _combos(loader, node):
        ref = loader.construct_scalar(node)
        combos_path = _ref_path(loader, ref)
        logger.debug(f'{u.Colors.YELLOW}!combos{u.Colors.RESET}: {ref} -> {combos_path}')
        data = yaml.safe_load(combos_path.read_text("utf-8"))
        params = data.get("params") or {}
        # 组名.键 -> 值：topic_s.1 -> 'VS/UPLINK/GE/BROADCAST/#'
        # 每组两种写法都支持：
        #   字典  {1: a, 2: b}      -> 键就是引用里的键（topic_s.1）
        #   列表  [a, b]            -> 下标从 1 开始自动编号（topic_s.1 / topic_s.2）
        # 嵌套也同样可引用（如 payload.tag.1）：各级字典/列表都展开成点路径
        #   payload.tag   -> 整个 tag 组；payload.tag.1 -> tag 组下键 1 的值
        values = {}
        def _flatten(prefix, value):
            values[prefix] = value
            if isinstance(value, dict):
                for key, val in value.items():
                    _flatten(f'{prefix}.{key}', val)
            elif isinstance(value, (list, tuple)):
                for index, val in enumerate(value, 1):
                    _flatten(f'{prefix}.{index}', val)
            #
        for name, group in params.items():
            _flatten(name, group)
            #

        def _value(token):
            '''
            combos 每行第一个元素是组合 id，直接写字面量（如 P1）；
            其余元素写「组名.键」（如 topic_s.1，嵌套如 payload.tag.1）时按 params 取值，
            匹配不到已有组名就原样保留，也可直接写字面量值
            '''
            if not isinstance(token, str):
                return token

            m = _COMBO_REF.match(token)
            if m and m.group('group') in params:
                if token not in values:
                    raise KeyError(f'{combos_path}: combos 引用了不存在的参数 "{token}"')
                #
                return values[token]
            #
            return token
            #

        # 必须返回纯 YAML 原生类型（list/dict/str/int...）：
        # pytest_yaml 会把 mark 重新 dump 再 yaml.safe_load，pytest.param 这种 Python 对象
        # 会变成 !!python/object/new:... 标签，safe_load 无法还原
        return [[_value(token) for token in combo] for combo in data["combos"]]
        #
    MySafeLoader.add_constructor("!combos", _combos)

@pytest.hookimpl(tryfirst=True, hookwrapper=False)
def pytest_collection_modifyitems(config, items):
    def _yaml_item_marks(item):
        yaml_data = getattr(item, 'yaml_data', None)
        if yaml_data is None:
            return []

        return getattr(yaml_data, 'mark', []) or []
        #
    def _yaml_item_matches(item, when):
        if when is None:
            return True
        if isinstance(when, str):
            return when == item.name or when in item.nodeid

        if isinstance(when, dict):
            params = getattr(getattr(item, 'callspec', None), 'params', {}) or {}
            for key, value in when.items():
                if key in ('name', 'nodeid'):
                    if value != item.name and value not in item.nodeid:
                        return False
                    continue
                if key not in params:
                    return False
                if isinstance(value, (list, tuple)):
                    if params[key] not in value:
                        return False
                else:
                    if params[key] != value:
                        return False
            return True

        return False
        #
    def _add_yaml_mark_to_item(item, mark):
        if isinstance(mark, dict) and 'when' in mark:
            when = mark['when']
            if not _yaml_item_matches(item, when):
                return
            mark = {k: v for k, v in mark.items() if k != 'when'}
            if not mark:
                return

        if isinstance(mark, str):
            item.add_marker(getattr(pytest.mark, mark))
            return

        if not isinstance(mark, dict):
            return

        if 'parametrize' in mark:
            return

        for key, value in mark.items():
            if key == 'skip':
                item.add_marker(pytest.mark.skip(reason=value))
            elif key == 'xfail':
                item.add_marker(pytest.mark.xfail(reason=value))
            elif key == 'skipif':
                if isinstance(value, str):
                    item.add_marker(pytest.mark.skipif(value))
                elif isinstance(value, dict):
                    conditions = value.get('conditions')
                    reason = value.get('reason')
                    if conditions is not None:
                        item.add_marker(pytest.mark.skipif(conditions, reason=reason))
                    else:
                        item.add_marker(pytest.mark.skipif(value))
            elif key == 'order':
                item.add_marker(pytest.mark.order(value))
            elif key == 'usefixtures':
                if isinstance(value, (list, tuple)):
                    item.add_marker(pytest.mark.usefixtures(*value))
                else:
                    item.add_marker(pytest.mark.usefixtures(value))
            elif key == 'filterwarnings':
                if isinstance(value, (list, tuple)):
                    item.add_marker(pytest.mark.filterwarnings(*value))
                else:
                    item.add_marker(pytest.mark.filterwarnings(value))
            else:
                marker = getattr(pytest.mark, key)
                if isinstance(value, (list, tuple)):
                    item.add_marker(marker(*value))
                elif isinstance(value, dict):
                    item.add_marker(marker(**value))
                else:
                    item.add_marker(marker(value))
        #

    for item in items:
        if getattr(item, 'yaml_data', None) is None:
            continue
        for mark in _yaml_item_marks(item):
            _add_yaml_mark_to_item(item, mark)
    #

# pytest.ini参数（如开关）
def pytest_addoption(parser):
    parser.addini(
        'example',
        'fixture 开关示例',
        type='bool',
        default=True
    )
    parser.addini(
        'report',
        '是否启用测试报告处理（清理旧结果目录并启动 Allure 服务）',
        type='bool',
        default=True
    )
    #

@pytest.fixture(scope="session", autouse=True)
def report(request):
    report_enabled = request.config.getini('report')
    if not report_enabled:
        yield
        return

    try:
        results_dir = os.path.join(os.getcwd(), 'allure-results')
        
        # 删除旧目录，避免残留文件/子目录污染
        if os.path.exists(results_dir): shutil.rmtree(results_dir)
        
        # 重新创建结果目录
        os.makedirs(results_dir, exist_ok=True)
        #
    except Exception as e:
        logger.error(f'清除 {results_dir} 失败: {e}')
        #

    yield

    try:
        allure_path = shutil.which("allure")
        if not allure_path:
            raise RuntimeError('allure 命令未找到，请确认 PATH 中存在 allure CLI')

        f1.proc.popen(f"{allure_path} serve allure-results")
        logger.info(f'测试报告正在打开, 请稍候5s...') # 进度条方案尝试未果
        #
    except Exception as e:
        logger.error(f'启动 allure 失败: {e}')
        #
    #

@pytest.fixture(scope="session", autouse=True)
def validate_framework_yml_keys(request):
    '''确保根目录及子目录下所有 framework.yml 的 top-level key 全局唯一'''
    root_dir = str(request.config.rootpath) if hasattr(request.config, 'rootpath') else os.path.abspath(os.path.dirname(__file__))

    framework_files = []
    for dirpath, _, filenames in os.walk(root_dir):
        if 'framework.yml' in filenames:
            framework_files.append(os.path.join(dirpath, 'framework.yml'))

    key_locations = {}
    for path in framework_files:
        with open(path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file) or {}

        if not isinstance(config, dict):
            continue

        for key in config:
            key_locations.setdefault(key, []).append(path)

    duplicates = {key: paths for key, paths in key_locations.items() if len(paths) > 1}
    if duplicates:
        messages = [f"'{key}' found in: {', '.join(paths)}" for key, paths in duplicates.items()]
        raise RuntimeError('framework.yml key duplicates found:\n' + '\n'.join(messages))
    #

@pytest.fixture(scope="session", autouse=True)
def example(request):
    '''
    示例
    # yml传参
    # step方式的调用示例(相对item方式)
    '''
    if sm.fixture.run(request, 'example'):
        debug = sm.fixture.debug(request)
        s.exec(step={'name': 'product1.src.example::example', 'args': {'a': 1, 'b': 2, 'debug': debug}})
    #
