import os
import requests
import logging
logger = logging.getLogger(__name__)

def setup_env(debug=False):
    if os.getenv("LOG_DEBUG_ENV_SETUP") == "1": debug = True
    if os.getenv("E_INIT") == "0": return # 临时调试用 

    # 不可访问时才start（避免连续start报错）
    try:
        resp = requests.get(f'{g.e.url8()}')
        resp.raise_for_status()
    except:
        u.func.call(name='common::ssh', args={'step': 'proc::run', 'name': 'svr_restart'}) # 确保http可访问等

    if '日志是否报错':
        log = u.func.call(name='common::ssh', args={'step': 'location_engine.src.log::log.filter', 'debug': debug})

        log = log['output']
        log_err = (log != '')
        #
    if '版本是否与配置相符 (考虑从日志中获取版本信息, 一并处理)':
        ver_match = True # 默认版本匹配
        try:
            resp = requests.get(f'{g.e.url8()}')
            resp.raise_for_status()
            info_e = resp.json()
            ver = info_e['version'][4:] if info_e else '' # 隐含访问失败情况下的 env_setup

            ver_conf = os.getenv("E_VER")
            
            ver_match = (ver == ver_conf)
            #
        except (requests.RequestException, ValueError, KeyError) as e:
            logger.debug(f"get engine version error: {e}")
        
    if '考虑HTTP_PORT是否可正常访问':
        pass

    '''按需初始化环境（"按需/必要时"思想）
        # 如果版本与配置不符，或运行日志报错，则初始化环境
        # 通过 step_handler ssh上去
    '''
    if debug: logger.debug(f"log_err: {log_err}, ver_match: {ver_match}")
    if log_err or not ver_match: 
        logger.info(f"init engine env ----------------------------------------------------------------------------")
        u.func.call(name='common::ssh', args={'step': 'proc::run', 'name': 'svr_copy'})

        u.func.call(name='common::ssh', args={'step': 'location_engine.src.csv::clr'})
        u.func.call(name='common::ssh', args={'step': 'location_engine.src.csv::add', 'new_line': {'stationMAC': os.getenv('BS_L_MAC_Y')}})

        u.func.call(name='common::ssh', args={'step': 'location_engine.src.ini::set', 'section': 'SYSTEM', 'key': 'FILTER_TAG', 'value': ''})
        u.func.call(name='common::ssh', args={'step': 'location_engine.src.ini::set', 'section': 'SYSTEM', 'key': 'HTTP_PORT', 'value': g.e.port8()})
        u.func.call(name='common::ssh', args={'step': 'location_engine.src.ini::set', 'section': 'SYSTEM', 'key': 'LOCATION_PORT', 'value': g.e.port5()})

        u.func.call(name='common::ssh', args={'step': 'proc::run', 'name': 'svr_restart'})
        u.func.call(name='http::gets_pre', args={'url': f'{g.e.url_beacons()}/{os.getenv("BEACON_1_Y")}'})
        logger.info(f"init engine env ----------------------------------------------------------------------------")
