# -*- coding: utf-8 -*-
"""
Created on Mon Jul  4 01:27:37 2022
分析日志文件，提取日志文件中记录的IQ信息，模拟基站向定位引擎逐一发送
@author: suhonghong
"""

# from definition import PROTOCOL_HEADER_BYTES
import sys
import time
from datetime import datetime
import socket
import struct
import getopt

UDP_PORT = 9999
PROTOCOL_HEADER_BYTES = 4

SEND_TO_HX_CLE = False     # 发给核心引擎
if SEND_TO_HX_CLE:
    UDP_PORT = 55554

IS_SIMULATE_DELAY_TIME = True
num = 100
IS_FILTER_MAC = False
filterMAC = [bytes.fromhex(mac) for mac in ['485100000FA2', '485100000DD2', '485100000C86', '485100000D1E', '4851000000BE',
                                            '485100000690', '485100000E03', '485100000EEE', '485100000ED8', '485100000664','48510000122E']]
# filterMAC = [bytes.fromhex(mac) for mac in ['485100000FA2', '485100000C86', '4851000000BE']]
# filterMAC = [bytes.fromhex(mac) for mac in ['485100000F5E', '485100000F1A', '485100000F6A', '485100000DE1',
#                                             '485100000EF8', '485100000EDC', '485100000E27', '485100000EEC']]

# filterMAC = [bytes.fromhex('485100000dd2')]

address = '127.0.0.1'
# address = '192.168.2.112'
BLE_CHANNEL_SEQ = [
    37, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 38, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 39
]
MIN_UDP_DATA_LOG_LEN = 167
IDX_LOGGER_TIME_END = 24
# IDX_UDP_DATA_START = 70
IDX_UDP_DATA_START = 71
UDP_DATA_FEATURE = '- DEBUG - read_from_udp_queue - recv udp data: '
# UDP_DATA_FEATURE = '- read_from_udp_queue - DEBUG - recv udp data: '
SLICE_UDP_DATA_FEATURE = slice(IDX_LOGGER_TIME_END, IDX_UDP_DATA_START)
# fn = 'lbse220704012445.log'
# fn = '5.log'

HX_IQ_LENGTH = 1050
VS_IQ_LENGTH = 1174
HX_HEADER_BYTES = 4
HX_DATA_BYTES = 23
HX_IQ_BYTES = 1047


def usage():
    print("Usage:")
    print("AnaLoggerFile Logfile")


def pack_HX_data(s_data):
    channel = s_data[8:10]
    RSSI = s_data[10:12]
    BSMAC = s_data[12:24]
    # BSMAC = '3cfad3b09fd3'
    TAG_MAC = s_data[24:36]
    USR_DATA = s_data[36:44]
    IQ_DATA = s_data[300:]
    top = '7e041a04'
    c = '0a'
    d = '0000'
    sum_data = top + BSMAC + c + TAG_MAC + USR_DATA + d + IQ_DATA + channel + RSSI
    b = bytearray.fromhex(sum_data)
    s = sum(b)
    SUM = hex(s)[-2:]

    part = []
    for i in range(32):
        DATA = IQ_DATA[i * 64:(i + 1) * 64]
        groups = [DATA[j:j + 4] for j in range(0, 64, 4)]
        I = groups[0::2]
        Q = groups[1::2]
        Iq = [n[2:] + n[:2] for n in I + Q]
        part.extend(Iq)

    IQ_result = ''.join(part)

    result = top + BSMAC + c + TAG_MAC + USR_DATA + d + IQ_result + channel + RSSI + SUM
    b_data = bytes.fromhex(result)

    RSSI = int(RSSI, 16)

    return b_data, RSSI


def main():
    global address
    opts, args = getopt.getopt(sys.argv[1:], "")
    # args = ['D:\实验\项目\山东纪委/2025-06-30.0007.lbse.log']
    if IS_FILTER_MAC:
        print('filter MAC: ', [mac.hex() for mac in filterMAC])
    if len(args) == 0:
        usage()
        sys.exit(1)
    elif len(args) == 1:
        fn = args[0]
    elif len(args) == 2:
        fn = args[0]
        address = args[1]

    udpc = None
    try:
        udpc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    except socket.error as msg:
        print(msg)
        sys.exit(-1)

    packetCount = 0
    startTime = time.time()
    lastTime = None
    with open(fn, 'r', encoding="utf-8") as f:
        for ln in f:
            if ln[SLICE_UDP_DATA_FEATURE] == UDP_DATA_FEATURE:
                if len(ln) < MIN_UDP_DATA_LOG_LEN:
                    print("Error line in file %s." % fn)
                    continue
                # delete 0x and \n in line
                s_data = ln[IDX_UDP_DATA_START + 2:-1]
                b_data = bytes.fromhex(s_data)

                if len(b_data) == VS_IQ_LENGTH or HX_IQ_LENGTH:
                    if len(b_data) == HX_IQ_LENGTH:
                        header, length, ver = struct.unpack('>BHB', b_data[:HX_HEADER_BYTES])
                        BS_MAC, cmd, MAC, usr_data_dw, _ = struct.unpack('>6sB6sLH',
                                                                         b_data[HX_HEADER_BYTES:HX_DATA_BYTES])
                        channel, RSSI, _ = struct.unpack('>BBB', b_data[HX_IQ_BYTES:])
                        did = BS_MAC.hex()[-2:]

                    elif len(b_data) == VS_IQ_LENGTH:
                        ver, did, cmd = struct.unpack('>BHB', b_data[:PROTOCOL_HEADER_BYTES])
                        channel, RSSI, BS_MAC, MAC = struct.unpack('>BB6s6s',
                                                                   b_data[PROTOCOL_HEADER_BYTES:PROTOCOL_HEADER_BYTES+14])
                    # 发给HX引擎数据重组
                    if SEND_TO_HX_CLE:
                        if len(b_data) == VS_IQ_LENGTH:  # VS基站日志转换成HX格式发给HX_CLE
                            b_data, RSSI = pack_HX_data(s_data)
                        # 心跳
                        bs = BS_MAC.hex()
                        heart1 = '7E001804'
                        # heart2 = '3CFAD3B09FD3'
                        heart2 = bs.upper()
                        heart3 = '0FFFFA0012F80800F9FFA20435B2'
                        heart = heart1+heart2+heart3
                        heart = bytes.fromhex(heart)

                    if IS_FILTER_MAC and (MAC not in filterMAC):
                        continue
                    # =============================================================================
                    #                 head = b_data[:4]
                    #                 head_c_old = b_data[:5]
                    #                 channel = b_data[4]
                    #                 new_channel = BLE_CHANNEL_SEQ[int((channel/2)-1)]  #temp for old data file error
                    #                 head_c = head + new_channel.to_bytes(1,'big')
                    #                 b_data = b_data.replace(head_c_old, head_c,1)
                    # =============================================================================
                    strTime = ln[:IDX_LOGGER_TIME_END - 1]
                    curTime = datetime.strptime(strTime, '%Y-%m-%d %H:%M:%S,%f').timestamp()
                    if lastTime is None:
                        lastTime = curTime

                    if IS_SIMULATE_DELAY_TIME:
                        delay = curTime - lastTime
                        time.sleep(delay)    # 无法精确睡眠时间，跟系统有关系
                    # else:
                    #     delay = 0.01
                    #     time.sleep(delay)
                    else:
                        a = 0
                        for delay in range(num):
                            a += 1

                    if SEND_TO_HX_CLE:
                        udpc.sendto(heart, (address, UDP_PORT))

                    udpc.sendto(b_data, (address, UDP_PORT))
                    packetCount += 1
                    t = time.strftime('%Y-%m-%d %H:%M:%S')
                    print(t, 'send msg: did[%r],cmd[%d], rssi[%d],mac[%s] to: (%s,%d)' % (
                    did, cmd, RSSI, MAC.hex(), address, UDP_PORT))
                    lastTime = curTime

                else:
                    continue
        totalTime = time.time() - startTime
        print('Total send [%d] IQ message in [%3.2f] second, average [%f] Packets per second.' % (
                packetCount, totalTime, packetCount / totalTime))
    udpc.close()
    sys.exit(0)


if __name__ == '__main__':
    main()
