import socket
import sys
import zlib
import time

def subscribe(ip=None, port=8328, timeout=None):
    # print('subscribe')

    ip = g.e.ip() if ip is None else ip

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_address = (ip, port)
    try:
        sock.sendto(b'subscribe:zlib', server_address)
        start_time = time.time()  # 记录开始时间
        while True:
            # print('while')
            if timeout is not None and time.time() - start_time > timeout:  # 检查是否超时
                print('Timeout reached, exiting...')
                break
            # print('if')
            data, server = sock.recvfrom(65535)
            # print('recvfrom')
            json = zlib.decompress(data)
            # print(json)
            return json
    except:
        print('Error:', sys.exc_info())
    finally:
        sock.close()

# @mockable('mock unsubscribe')
@mockable()
def unsubscribe(ip=None, port=8328):
    ip = g.e.ip() if ip is None else ip

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_address = (ip, port)
    sock.sendto(b'unsubscribe', server_address)

    return True
