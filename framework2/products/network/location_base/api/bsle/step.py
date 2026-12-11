# import requests
import math

import os
match os.getcwd():
    case path if path.endswith('bsle'):
        from simulatebs import simulatebs, simulatebs_batch  # 模拟基站
    case path if path.endswith('mycode'):
        from project.vs.product.location_base.api.bsle.simulatebs import simulatebs, simulatebs_batch
    case path if path.endswith('vs'):
        from product.location_base.api.bsle.simulatebs import simulatebs, simulatebs_batch

def validator_position(resp, status_code=None, json = None, **kwargs,):
    STATUS_OK = 200
    resp_json = resp.json()
    assert(status_code == STATUS_OK)
    print(f"AoA Position : x : {resp_json['x']}   y : {resp_json['y']}   z : {resp_json['z']}")
    for key in json:
        assert(math.isclose(resp_json[key], json[key],rel_tol=0.1))
           
def step_handler(item, name, args=None, config=None, mocker=None, debug=False):
    match name:
        case "simulatebs":  # 模拟基站
            simulatebs(**args)
        case "simulatebs_batch":  # 新增批量发送支持
            simulatebs_batch(**args)

    return True
