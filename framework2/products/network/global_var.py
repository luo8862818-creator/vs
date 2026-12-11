'''全局变量或常量
    - 又一配置文件机制
        - 集中一处维护原则
        - 在yml基础上用(从yml配置项演化而来的配置项,如算法运算或字符串处理)
        - yml用例中也可以用

    - 简洁命名g, 方便引用g.x
    - import g(不能 from g import x, 会创建新的变量)
'''

import yaml
import queue
import logging
from pathlib import Path, PurePosixPath

from utils import common as u # 底层通用工具统一从 utils/common 取(方向: 框架下层依赖上层工具, 不反向)
logger = logging.getLogger(__name__)

'''可能存在多个引擎环境, 此为当前使用的那个(yaml用例中也能引用)
        面向对象架构(最规范)
'''
class PytestYaml: # 考虑自定义EngineConfig
    def get_arch_cfg(cls, arm, x86, win = None):
        match arch:
            case 'Arm':
                cfg_t = arm # tmp
            case 'X86':
                cfg_t = x86
            case 'Win':
                cfg_t = win
        return cfg_t
    
    if '在用平台':
        @classmethod
        def ip(cls): return cfg['E'][arch]['IP']
        @classmethod
        def user(cls): return cfg['E'][arch]['USER']
        @classmethod
        def password(cls): return cfg['E'][arch]['PASSWORD']
        @classmethod
        def port8(cls): return cfg['E'][arch]['PORT8']
        @classmethod
        def port5(cls): return cfg['E'][arch]['PORT5']

    if '路径配置':
        @classmethod
        def path_ver(cls): return f"{home}/res/{cfg['E']['VER']}"
        @classmethod
        def path_ver_e(cls): return f"{cls.path_ver()}/VSLE_Linux{arch}"
        @classmethod
        def path_ver_ini(cls): return f"{cls.path_ver_e()}/config.ini"
        @classmethod
        def path_ver_csv(cls): return f"{cls.path_ver_e()}/stations.csv"
        @classmethod
        def path_ver_log(cls): return f"{cls.path_ver_e()}/output.log"

        @classmethod
        def path_ea(cls, arch): # 带arch参数 # 不只默认,可在测试过程中动态改变
            match arch:
                case 'Arm' | 'X86':
                    cfg_t = PurePosixPath(cfg['E']['Arm']['HOME']) / f"VSLE_Linux{arch}"
                case 'Win':
                    cfg_t = Path(cfg['E']['Win']['HOME']) / 'VSLE_Windows'
            return cfg_t
            #
        @classmethod
        def path_eas(cls): return str(cls.path_ea(arch)) # str
        @classmethod
        def path_e(cls): return cls.path_ea(arch) # 配置文件默认的
        @classmethod
        def path_es(cls): return str(cls.path_e()) # str
        @classmethod
        def path_ini(cls): return f'{cls.path_es()}/config.ini'
        @classmethod
        def path_csv(cls): return f'{cls.path_es()}/stations.csv'
        @classmethod
        def path_log(cls): return f'{cls.path_es()}/output.log'

    if 'URL配置':
        @classmethod
        def url_ip(cls): return f'http://{cls.ip()}'
        @classmethod
        def url8(cls): return f'{cls.url_ip()}:{cls.port8()}'
        @classmethod
        def url_config(cls): return f'{cls.url8()}/config'
        @classmethod
        def url_statistics(cls): return f'{cls.url8()}/statistics'
        @classmethod
        def url_beacons(cls): return f'{cls.url8()}/beacons'
        @classmethod
        def url_beacon1(cls): return f"{cls.url_beacons()}/{cfg['BEACON'][1]['Y']}"
        @classmethod
        def url_beacon2(cls): return f"{cls.url_beacons()}/{cfg['BEACON'][2]['Y']}"
        @classmethod
        def url_locators(cls): return f'{cls.url8()}/locators'
        @classmethod
        def url_locator1(cls): return f'{cls.url_locators()}/{cfg['BS'][1]['Y']}'
        @classmethod
        def url_maps(cls): return f'{cls.url8()}/maps'
        @classmethod
        def url5(cls): return f'{cls.url_ip()}:{cls.port5()}'

    if '~': # other
        @classmethod
        def step_yml(cls):
            with open('./steps.yml', 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        @classmethod
        def beacon1_filter(cls): return f"\'{':'.join(cfg['BEACON'][1]['Y'].split(':')[:3])}\'"

'''用前再实例化覆盖
    按需实例化，以实现“实例时数据共享”

    engine最简命名e(实在是常用)
'''
e = PytestYaml() 

# 变量
q = queue.Queue() # 线程间通信机制, yml用例中应该不会用?

# 常量
# 兼容旧引用: load / mac_from_int 已收敛到 utils/common (上层与下层共用, 上层不再依赖本模块)
load = u.yml.load
mac_from_int = u.mac_from_int

cfg = load('./framework2/products/network/config.yml') # 更直接获取（不再绕一道环境变量）
arch = cfg['E']['ARCH']
home = cfg['E'][arch]['HOME']

def cmds_get(args):
    name = args['name']

    svr_stop = f'''
                    pushd {e.path_es()}
                    if [ 1 ]; then
                        chmod u+x ./StopVSLE_{arch}
                        ./StopVSLE_{arch}
                    fi
                    popd
                '''

    match name:
        case 'svr_copy':
            license_sfx = '3_080' if '3.80' in e.ip() else '4_132'

            cmds = [
                f'''
                    pushd {e.path_es()}
                    if [ 1 ]; then
                        cd {home}
                        rm -rdf {home}/VSLE_Linux{arch}
                        cp -a {e.path_ver()}/VSLE_Linux{arch} .
                        cd ./VSLE_Linux{arch}
                        cp {home}/res/vs_license_{license_sfx}.dat license/vs_license.dat
                        cp -rf {home}/res/map/all/maps .
                        chmod +x VSLE
                        chmod +x StopVSLE_{arch}
                    fi
                    popd
                '''
            ]
        case 'copy':
            cmds = [
                f'''
                    pushd {e.path_es()}
                    if [ 1 ]; then
                        cd {home}
                        cd ./VSLE_Linux{arch}
                        cp -rf {home}/res/map/all/maps .
                    fi
                    popd
                '''
            ]

        case 'ini_set':
            cmds = [
                rf'''
                    cd {e.path_es()}
                    sed -i '/^\[SYSTEM\]/,/^\[/ s/^HTTP_PORT *=.*/HTTP_PORT = 8232/' config.ini
                '''
            ]
        case 'ini_sets':
            cfg_mod = args.get('cfg') or {}

            # 为每个 (section, key, value) 生成一条 sed 替换表达式
            # 用 | 作分隔符，避免 value 含 / 时破坏 sed 语法
            sed_exprs = []
            for section, kvs in cfg_mod.items():
                for key, value in kvs.items():
                    # 只改第一个匹配（避免重复 key 行被连带修改），section 范围限定
                    sed_exprs.append(
                        f"/^\\[{section}\\]/,/^\\[/ s|^\\s*{key}\\s*=.*|{key} = {value}|"
                    )

            # 多个 -e 串联，一次 sed 调用完成全部修改（原地修改 config.ini）
            sed_cmd = ' \\\n        '.join(f"-e '{expr}'" for expr in sed_exprs)
            cmds = [
                f'''
                    cd {e.path_es()}
                    sed -i \\
                        {sed_cmd} \\
                        config.ini
                '''
            ]

        case 'csv_clr':
            cmds = [
                f'''
                    cd {e.path_es()}
                    sed -i '1!d' stations.csv
                '''
            ]
        case 'csv_add':
            bs_list = args['bs'] if isinstance(args['bs'], list) else [args['bs']]
            bs_cmds = '\n'.join(f'echo {bs} >> stations.csv' for bs in bs_list)
            cmds = [
                f'''
                    cd {e.path_es()}
                    {bs_cmds}
                '''
            ]
        case 'csv_mod':
            cfg_mod = args.get('cfg') or {}

            assign_lines = []
            for mac, kvs in cfg_mod.items():
                for key, value in kvs.items():
                    # 值为列表时, 视为CSV字段内容的多段, 用逗号拼接(如 beaconMAC: [mac1, mac2] -> mac1,mac2)
                    if isinstance(value, list):
                        # beaconMAC 列表中的整数元素是插件把MAC按60进制换算后的结果, 先反向还原
                        if key == 'beaconMAC':
                            value = ','.join(mac_from_int(v) if isinstance(v, int) else str(v) for v in value)
                        else:
                            value = ','.join(str(v) for v in value)
                    else:
                        # beaconMAC 单个整数同理由插件60进制换算而来, 反向还原
                        if key == 'beaconMAC' and isinstance(value, int):
                            value = mac_from_int(value)
                        else:
                            value = str(value)
                    # 转义反斜杠与双引号, 使值可安全嵌入 awk 字符串字面量(值可为已带双引号的完整CSV字段)
                    value = value.replace('\\', '\\\\').replace('"', '\\"')
                    assign_lines.append(
                        f'a["{mac}","{key}"]="{value}"'
                    )

            awk_assign = '\n        '.join(assign_lines)
            cmds = [
                f'''
                    cd {e.path_es()}
                    awk '
                        BEGIN {{
                            {awk_assign}
                        }}
                        # 按CSV规则切分一行(识别引号内的逗号), 结果放入 f[1..n], 返回字段数
                        function split_csv(line, f,   n, i, c, inq, field) {{
                            n = 0
                            field = ""
                            inq = 0
                            for (i = 1; i <= length(line); i++) {{
                                c = substr(line, i, 1)
                                if (c == "\\\"") {{ inq = !inq }}
                                else if (c == "," && !inq) {{ n++; f[n] = field; field = "" }}
                                else {{ field = field c }}
                            }}
                            n++; f[n] = field
                            return n
                        }}
                        NR == 1 {{
                            ncols = split_csv($0, hf)
                            delete col
                            for (i = 1; i <= ncols; i++) {{
                                h = hf[i]
                                gsub(/^[ \\t\\r]+|[ \\t\\r]+$/, "", h)
                                col[h] = i
                            }}
                            print
                            next
                        }}
                        # 数据行：按 stationMAC 定位, 逐列名覆盖; 回写收敛到表头列数, 清除历史多余字段
                        NR > 1 {{
                            nf = split_csv($0, f)
                            mac = f[col["stationMAC"]]
                            gsub(/^[ \\t\\r]+|[ \\t\\r]+$/, "", mac)
                            for (k in a) {{
                                split(k, kv, SUBSEP)
                                if (kv[1] == mac && (kv[2] in col)) {{
                                    f[col[kv[2]]] = a[k]
                                }}
                            }}
                            out = ""
                            for (i = 1; i <= ncols; i++) {{
                                v = f[i]
                                if (v ~ /[,"]/) {{
                                    gsub(/"/, "\\"\\"", v)
                                    v = "\\"" v "\\""
                                }}
                                out = out (i > 1 ? "," : "") v
                            }}
                            print out
                        }}
                    ' stations.csv > stations.csv.tmp && mv stations.csv.tmp stations.csv
                '''
            ]

        case 'svr_stop':
            cmds = [svr_stop]
        case 'svr_restart':
            cmds = [
                svr_stop,
                f'''
                    pushd {e.path_es()}
                    if [ 1 ]; then
                        chmod u+x ./VSLE
                        nohup ./VSLE > output.log 2>&1 &
                    fi
                    popd
                '''
            ]

        case 'filter':
            cmds = [
                f'''
                    cd {e.path_es()}
                    grep -m1 -E {args['pattern']} output.log
                '''
            ]

        case _:
            logger.error(f'proc::run: {name} not found')
            raise
            #
        #
    return cmds
    #
