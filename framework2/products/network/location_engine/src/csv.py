import logging
import pandas as pd
from pydantic import BaseModel

from errcode import ec
from ... import global_var as g
from utils import framework1 as f1
from utils.sanmu import step as s
logger = logging.getLogger(__name__)

def add(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    new_line = args.get('new_line', None) 

    try:
        # 默认值
        default_values = {
            'stationName': '',
            'MAP': 'map1',
            'stationMAC': '48:51:ab:01:01:02',
            'X': '6.9',
            'Y': '1.7',
            'Z': '3.0',
            'azimuths': '0',
            'elevations': '0',
            'RSSI': '',
            'beaconMAC': ''
        }
        
        # 合并用户传入的值
        if new_line: default_values.update(new_line)
        
        # 读取现有数据
        df = pd.read_csv(g.e.path_csv())
        
        # 创建新行DataFrame
        new_row = pd.DataFrame([default_values])
        
        # 添加新行
        df = pd.concat([df, new_row], ignore_index=True)
        
        # 写回文件,确保末尾有换行
        df.to_csv(g.e.path_csv(), index=False, lineterminator='\n')

        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def clr(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})

    try:
        # 读取现有数据以保留标题行
        df = pd.read_csv(g.e.path_csv())
        
        # 创建一个空的DataFrame,但保留列名
        df = df.iloc[0:0]
        
        # 写回文件
        df.to_csv(g.e.path_csv(), index=False, lineterminator='\n')

        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def mod(step=None):
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    target_mac = args['bs_mac']
    column = args['field']
    raw_value = args['value']
    # pytest-yaml-sanmu 会把"纯数字、冒号分隔"的字符串(如全数字MAC 48:52:01:00:01:42)
    #   按60进制(时:分:秒)换算成整数(37998936102); 此处反向还原为MAC, 其余情况原样
    if column == 'beaconMAC' and isinstance(raw_value, int):
        new_value = g.mac_from_int(raw_value)
    else:
        new_value = str(raw_value)

    try:
        # 读取所有行
        with open(g.e.path_csv(), mode='r', encoding='utf-8') as file:
            lines = file.readlines()
        
        if not lines:
            print("文件为空,无法更新")
            return f1.result(code=ec.FAIL)
        
        # 解析表头
        header_line = lines[0].strip()
        header = header_line.split(',')
        
        if "stationMAC" not in header:
            print("错误: CSV 文件中没有 stationMAC 列")
            return f1.result(code=ec.FAIL)
        mac_index = header.index("stationMAC")
        
        # 确定要修改的列的索引
        if isinstance(column, str):
            if column not in header:
                print(f"错误：列名 '{column}' 不存在")
                return f1.result(code=ec.FAIL)
            col_index = header.index(column)
        elif isinstance(column, int):
            if column >= len(header):
                print(f"错误：列索引 {column} 超出范围")
                return f1.result(code=ec.FAIL)
            col_index = column
        else:
            print("错误: column 参数必须是列名(str)或列索引(int)")
            return f1.result(code=ec.FAIL)
        
        updated_count = 0
        target_mac_lower = target_mac.lower()
        
        # 处理数据行
        for i in range(1, len(lines)):
            line = lines[i].strip()
            if not line:
                continue
                
            # 解析CSV行,考虑引号包裹的字段
            row = []
            in_quotes = False
            current_field = ""
            
            for char in line:
                if char == '"':
                    in_quotes = not in_quotes
                elif char == ',' and not in_quotes:
                    row.append(current_field)
                    current_field = ""
                else:
                    current_field += char
            row.append(current_field)  # 添加最后一个字段
            
            if len(row) > mac_index and row[mac_index].lower() == target_mac_lower:
                # 检查新值是否包含特殊字符,如果是则用双引号包裹
                if any(char in new_value for char in [',', ';', '"', '\n', '\r']):
                    formatted_value = f'"{new_value}"'
                else:
                    formatted_value = new_value
                
                # 更新字段值
                if len(row) > col_index:
                    row[col_index] = formatted_value
                
                # 重新构建CSV行
                new_line = ','.join(row) + '\n'
                lines[i] = new_line
                updated_count += 1
        
        if updated_count == 0:
            print(f"未找到 stationMAC 为 {target_mac} 的行")
            return f1.result(code=ec.FAIL)
        
        # 重新写入文件
        with open(g.e.path_csv(), mode='w', encoding='utf-8', newline='') as file:
            file.writelines(lines)
        
        print(f"成功更新 {updated_count} 行(stationMAC = {target_mac})")
        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
def mods(step=None):
    '''批量修改 CSV 字段(功能同 shell 版 proc::run csv_mod)
        cfg: {mac: {key: value}}  # 每个 mac 可同时改多列
    '''
    class Args(BaseModel):
        pass
        #

    if step is None: step = s.step()
    args = step.get('args', {})
    cfg_mod = args.get('cfg') or {}

    # 与 shell 版 csv_mod 一致: 预先规整 cfg 中每个值为最终CSV字段内容
    #   - 列表视为字段内容的多段, 用逗号拼接 (beaconMAC 列表内整数是插件把MAC按60进制换算的结果, 先反向还原)
    #   - 标量转 str (beaconMAC 单个整数同理反向还原)
    assign = {}  # {mac: {key: value}}
    for mac, kvs in cfg_mod.items():
        row_map = {}
        for key, value in kvs.items():
            if isinstance(value, list):
                if key == 'beaconMAC':
                    value = ','.join(g.mac_from_int(v) if isinstance(v, int) else str(v) for v in value)
                else:
                    value = ','.join(str(v) for v in value)
            else:
                if key == 'beaconMAC' and isinstance(value, int):
                    value = g.mac_from_int(value)
                else:
                    value = str(value)
            row_map[key] = value
        assign[mac] = row_map

    def split_csv(line):
        # 与 awk split_csv 一致: 引号内不切分, 并去除所有引号字符
        fields = []
        field = ''
        in_quotes = False
        for c in line:
            if c == '"':
                in_quotes = not in_quotes
            elif c == ',' and not in_quotes:
                fields.append(field)
                field = ''
            else:
                field += c
        fields.append(field)
        return fields

    def trim(s):
        # 与 awk gsub(/^[ \t\r]+|[ \t\r]+$/, "", h) 一致
        return s.strip(' \t\r')

    try:
        path = g.e.path_csv()
        with open(path, mode='r', encoding='utf-8') as file:
            lines = file.readlines()

        if not lines:
            print("文件为空,无法更新")
            return f1.result(code=ec.FAIL)

        # 表头: 按CSV规则切分, 列名去空白后建立 列名->1基索引 的映射(重复列名后者覆盖)
        header_line = lines[0].rstrip('\n')
        header = split_csv(header_line)
        col = {}
        for i, h in enumerate(header, start=1):
            col[trim(h)] = i
        if 'stationMAC' not in col:
            print("错误: CSV 文件中没有 stationMAC 列")
            return f1.result(code=ec.FAIL)
        mac_idx = col['stationMAC']
        ncols = len(header)

        out = [header_line + '\n']
        # 数据行: 全部重建(与awk一致, 空行也会被重建为表头列数的空字段行), 收敛到表头列数
        for i in range(1, len(lines)):
            line = lines[i].rstrip('\n')
            fields = split_csv(line)
            # 字段数不足时按空串处理(与awk对未定义字段返回空一致)
            row_mac = trim(fields[mac_idx - 1] if mac_idx - 1 < len(fields) else '')
            for mac, kvs in assign.items():
                if mac == row_mac:
                    for key, value in kvs.items():
                        if key in col:
                            fields[col[key] - 1] = value
            # 重建: 只输出前 ncols 列, 清除历史多余字段; 含 , 或 " 的字段加双引号包裹并转义
            rebuilt = []
            for j in range(1, ncols + 1):
                v = fields[j - 1] if j - 1 < len(fields) else ''
                if ',' in v or '"' in v:
                    v = '"' + v.replace('"', '""') + '"'
                rebuilt.append(v)
            out.append(','.join(rebuilt) + '\n')

        with open(path, mode='w', encoding='utf-8', newline='') as file:
            file.writelines(out)

        print(f"csv_mods 完成, 共处理 {len(cfg_mod)} 个基站配置")
        return f1.result()
        #
    except Exception as e:
        logger.error(f"{e}")
        raise
        #
    #
