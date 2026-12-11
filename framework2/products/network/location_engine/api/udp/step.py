import os
from product.location_engine.api.udp.api import subscribe, unsubscribe

def step_handler(item, name, args=None, config=None, mocker=None, debug=False):
    # print(os.path.abspath(__file__))

    match name:
        case 'subscribe_udp':
            match os.getenv('ENV_TF', ''):
                case e if 'mock' in e:
                    mock_result = (
                        b'{"type": "sensors", "data": {"48510008f323": {"x": 7.05, "y": 0.45, "z": 0.75, "rssi": 90, "updatedAt": 1758011650, "userData": [9, 0, 60, 205], "userDataTs": 1758011650, "lastGateway": "4851ab050016", "nearestGateway": "4851ab050016", "mapID": "map1"}, "48510008f329": {"x": 7.05, "y": 0.45, "z": 0.75, "rssi": 90, "updatedAt": 1758011650, "userData": [9, 0, 60, 205], "userDataTs": 1758011650, "lastGateway": "4851ab050016", "nearestGateway": "4851ab050016", "mapID": "map1"}, "48510008f324": {"x": 7.05, "y": 0.45, "z": 0.75, "rssi": 90, "updatedAt": 1758011650, "userData": [9, 0, 60, 205], "userDataTs": 1758011650, "lastGateway": "4851ab050016", "nearestGateway": "4851ab050016", "mapID": "map1"}, "48510008f32a": {"x": 7.05, "y": 0.45, "z": 0.75, "rssi": 90, "updatedAt": 1758011650, "userData": [9, 0, 60, 205], "userDataTs": 1758011650, "lastGateway": "4851ab050016", "nearestGateway": "4851ab050016", "mapID": "map1"}, "48510008f330": {"x": 7.05, "y": 0.45, "z": 0.75, "rssi": 90, "updatedAt": 1758011650, "userData": [9, 0, 60, 205], "userDataTs": 1758011650, "lastGateway": "4851ab050016", "nearestGateway": "4851ab050016", "mapID": "map1"}}}',
                        'Timeout reached, exiting...'
                    )

                    mock_subscribe = mocker.patch('product.location_engine.api.udp.api.subscribe', return_value=mock_result)
                    result = mock_subscribe()
                    for item in result:
                        print(item)
                case _:
                    result = subscribe(timeout=0.001)
        case 'unsubscribe':
            result = unsubscribe()
            
    return result
