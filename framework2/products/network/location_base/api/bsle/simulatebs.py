# -*- coding: utf-8 -*-
"""
Created on 2025-05-28
@author: suhonghong
@Description:
"""

import socket
import struct
# import definition as df
import product.location_base.api.bsle.definition as df
import time
import math
import numpy as np
import os

# aoa_core_lib.py中定义的常量
REF_SAMPLE_NUM = 32
SAMPLE_NUM_PER_SWITCH = 8

ANTENNA_SPACE = 6.25e-2
ANTENNA_PATCH_X = 0
ANTENNA_PATCH_Y = 0
MAX_ANTENNA_NUM = 18  # 18 patch
SPEEED_OF_LIGHT = 3e8
BLE_CHANNEL_SEQ = [37, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 38, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 39,]
BLE_AD_CHANNEL = [37, 38, 39]  # 蓝牙广播信道
BLE_START_FREQUENCY = 2.402e9  # Hz
BLE_SUB_BAND_WIDTH = 2.0e6  # Hz
BLE_FREQUENCY_SHIFT = 250.0 * 1000  # GFSK调制时载波的250KHz频率偏移


def setAntCord():
    # antenna 0 as coordinates (0,0)
    cord_45 = ANTENNA_SPACE * math.sqrt(0.5)
    ant_cord_1 = [
        [0, 0],  # 0
        [ANTENNA_SPACE, 0],
        [cord_45, -cord_45],
        [0, -ANTENNA_SPACE],
        [-cord_45, -cord_45],
        [-ANTENNA_SPACE, 0],
        [-cord_45, cord_45],
        [0, ANTENNA_SPACE],
        [cord_45, cord_45],  # 8
    ]
    ant_cord_2 = []  # 馈点2对应天线，应该还是按几何中心算？
    for cord in ant_cord_1:
        x, y = cord
        ant_cord_2.append([x + ANTENNA_PATCH_X, y - ANTENNA_PATCH_Y])
    return ant_cord_1 + ant_cord_2


ANTENNA_CORDINATES = setAntCord()


def GetDistanceOfAntennas(aid1, aid2):
    """
    Parameters
    ----------
    aid1 : TYPE
        id of Antenna1.
    aid2 : TYPE
        id of antenna2.

    Returns
    -------
    TYPE
        distance between antenna1 and antenna2.

    """
    if (aid1 >= MAX_ANTENNA_NUM) or (aid2 >= MAX_ANTENNA_NUM):
        return None

    x1, y1 = ANTENNA_CORDINATES[aid1]
    x2, y2 = ANTENNA_CORDINATES[aid2]
    distance = math.hypot(x2 - x1, y2 - y1)

    return distance


def GetWaveLengthByChannel(Channel):
    if Channel not in BLE_CHANNEL_SEQ:
        return None
    idx = BLE_CHANNEL_SEQ.index(Channel)
    freq = BLE_START_FREQUENCY + BLE_SUB_BAND_WIDTH * idx
    freq = freq + BLE_FREQUENCY_SHIFT
    # logger.debug('freq is %f'%freq)
    return SPEEED_OF_LIGHT / freq


SNR = 100000000
# NOISE_MODE = 'AM_ONLY'  # 'AM_ONLY'表示只对信号幅度施加噪声， 'ALL'表示对相位和幅度施加噪声
NOISE_MODE = "ALL"  # 'AM_ONLY'表示只对信号幅度施加噪声， 'ALL'表示对相位和幅度施加噪声
MAX_RV_BUF_LEN = 1024
NORM_IQ_COEFF = 2000.0  # 与实际信号强度匹配，适合基站处理的信号幅值（也即I,Q的模）
MIN_TAG_BS_DISTANCE = 0.05  # 基站与信标之间的最小距离（米），距离太小不遵循平方反比衰减规则
TEST_BLE_CHANNEL = 38
TEST_RSSI = 90
DEVICE_ID = 0x1012
# freq difference (CFO, Carrier Frequency Offsets) 60ppm * 2.4GHz, sugest CFO < 250ppm (about 600KHz)
freq_diff = 80e-6 * 2.4e9
# freq_diff = 0


IS_AUTHENTICATION = False

lbse_port = 9999

IQ_DATA = [
    (3, 0, 21, 34, 1, 32, 22, 2, 10, 34),
    (3, 0, 21, 34, 1, 32, 22, 2, 44, 24),
    (3, 0, 21, 34, 1, 32, 22, 2, 90, 14),
]


def genTestIQ(test_x=1, test_y=0, test_z=2, snr=SNR):
    tag_bs_distance = math.hypot(test_x, test_y, test_z)

    # 假设在真空中传输，接收信号功率(norm_iq^2)随距离平方衰减
    if tag_bs_distance <= MIN_TAG_BS_DISTANCE:
        norm_iq = NORM_IQ_COEFF
        # logger.error("Distance between Tag and Bs is too short.")
    else:
        norm_iq = NORM_IQ_COEFF / tag_bs_distance

    ref_iqs = ()

    aid_seq = df.AID_SWITCH_SEQ.copy()
    ref_aid = df.AID_REF
    ref_x, ref_y = ANTENNA_CORDINATES[ref_aid]
    assert (ref_x == 0) and (ref_y == 0)

    noise_pwr = (norm_iq**2) / snr

    phase_diff_f = 2 * math.pi * freq_diff * df.SAMPLE_SPACE
    for i in range(REF_SAMPLE_NUM):  # 32 ref IQs
        RefIQ_I = int(norm_iq * math.cos(phase_diff_f * i))
        RefIQ_Q = int(norm_iq * math.sin(phase_diff_f * i))
        ref_iqs = ref_iqs + (RefIQ_I, RefIQ_Q)

    current_phase_diff_f = phase_diff_f * i

    switch_iqs = ()
    seq = 0
    M = len(aid_seq)
    np.random.seed(1)
    noise_I = np.random.multivariate_normal(mean=np.zeros(M), cov=0.5 * noise_pwr * np.diag(np.ones(M)), size=SAMPLE_NUM_PER_SWITCH,).T
    np.random.seed(2)
    noise_Q = np.random.multivariate_normal(mean=np.zeros(M), cov=0.5 * noise_pwr * np.diag(np.ones(M)), size=SAMPLE_NUM_PER_SWITCH,).T
    for index, aid in enumerate(aid_seq):
        x, y = ANTENNA_CORDINATES[aid]
        ab = math.hypot(x, y) * math.hypot(test_x, test_y, test_z)
        if ab == 0:
            cos_theta = 0  # cos(theta) = 0
        else:
            cos_theta = (x * test_x + y * test_y + 0 * test_z) / ab
        d = GetDistanceOfAntennas(ref_aid, aid)
        wave_length = GetWaveLengthByChannel(TEST_BLE_CHANNEL)

        # 计算由于到达角度引入的相位phi_0
        phi_0 = 2 * math.pi * d * cos_theta / wave_length
        current_phase_diff_f = current_phase_diff_f + 2 * math.pi * freq_diff * df.SWITCH_SPACE
        seq = seq + 1
        for j in range(SAMPLE_NUM_PER_SWITCH):
            if NOISE_MODE == "AM_ONLY":
                I_ = int((norm_iq + noise_I[index, j]) * math.cos(phi_0 + current_phase_diff_f))
                Q_ = int((norm_iq + noise_I[index, j]) * math.sin(phi_0 + current_phase_diff_f))
            else:
                I_ = int(norm_iq * math.cos(phi_0 + current_phase_diff_f) + noise_I[index, j])
                Q_ = int(norm_iq * math.sin(phi_0 + current_phase_diff_f) + noise_Q[index, j])

            switch_iqs = switch_iqs + (I_, Q_)
            current_phase_diff_f = current_phase_diff_f + 2 * math.pi * freq_diff * (df.SAMPLE_SPACE)
    return ref_iqs + switch_iqs


def simulatebs(bs_mac=None, tag_mac=None, x=0, y=0, z=0, bs_height=2.5, dst_ip=None, **kwargs,):
    # 模拟基站
    # 1. 生成IQ数据
    # 2. 发送IQ数据

    dst_ip = g.e.ip() if dst_ip is None else dst_ip

    lbse_address = dst_ip
    # print("Authentication : ", IS_AUTHENTICATION)
    iqs = []
    udpc = None

    try:
        int_bs_mac = int(bs_mac, 16)  # 将输入的字符转换为16进制数值
        bs_mac = int.to_bytes(int_bs_mac, 6, "big")
        int_tag_mac = int(tag_mac, 16)  # 将输入的字符转换为16进制数值
        tag_mac = int.to_bytes(int_tag_mac, 6, "big")
        udpc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        x = float(x)
        y = float(y)
        z = float(bs_height) - float(z)  # 基站与信标的距离
    except Exception as e:
        print("Error : %s." % e)
        return
    print("xyz:", x, y, z)
    iqs.append(genTestIQ(x, y, z))

    # request sync timer
    oldTimestamp = time.time()
    timestamp = int(oldTimestamp)
    # message = bs_mac + int.to_bytes(timestamp, 4, "big")
    msg = struct.pack(">BHB6sL", df.PROTOCAL_VERSION, 0xFFFF, df.CMD_REQ_TIME, bs_mac, timestamp)

    if IS_AUTHENTICATION:
        pass
    else:
        sid = DEVICE_ID

    startTime = time.time()
    packetCount = 0
    delay_num = 30
    repeat_num = 5
    for j in range(repeat_num):
        tag_mac = int.to_bytes(int_tag_mac, 6, "big")
        int_tag_mac = int_tag_mac + 1
        if (j % delay_num) == 0:
            pass
            time.sleep(0.15)
        for iqv in iqs:
            num = len(iqv)  # number of I and Q
            # msg = struct.pack('>3B'+n*'BHH',PROTOCAL_VERSION,CMD_SEND_IQ,*iqv)
            if 1 == df.PROTOCAL_VERSION:  # iq without bs_mac
                msg = struct.pack(
                    ">BHBBB6s" + str(num) + "h",
                    df.PROTOCAL_VERSION,
                    sid,
                    df.CMD_SEND_IQ,
                    TEST_BLE_CHANNEL,
                    TEST_RSSI,
                    tag_mac,
                    *iqv,
                )
                print("send msg CMD_SEND_IQ to:", (lbse_address, lbse_port))
            elif 2 == df.PROTOCAL_VERSION:  # iq with bs_mac and user_data inclusive with iq value
                byte_user_data = [9, 0, 60, 205]
                # 使用struct模块将字节数组转换为DWORD  (long类型)
                dw_user_data = struct.unpack(">L", bytes(byte_user_data))[0]

                msg = struct.pack(
                    ">BHBBB6s6sL" + str(num) + "h",
                    df.PROTOCAL_VERSION,
                    sid,
                    df.CMD_SEND_IQ_WITH_BSMAC,
                    TEST_BLE_CHANNEL,
                    TEST_RSSI,
                    bs_mac,
                    tag_mac,
                    dw_user_data,
                    *iqv,
                )
                print("send msg CMD_SEND_IQ_WITH_BSMAC to:", (lbse_address, lbse_port))

            packetCount = packetCount + 1
            udpc.sendto(msg, (lbse_address, lbse_port))
            # print('msg', 'bs_mac', bs_mac, 'tag_mac', tag_mac)
            # print('send msg CMD_SEND_IQ to:', (lbse_address, lbse_port))
    totalTime = time.time() - startTime
    print("Total send [%d] IQ message in [%3.2f] second, average [%f] Packets per second." % (packetCount, totalTime, packetCount / totalTime))

    time.sleep(0.5)

    msg = struct.pack(">BHB", df.PROTOCAL_VERSION, sid, df.CMD_SEND_AL)
    udpc.sendto(msg, (lbse_address, lbse_port))
    print("send msg CMD_SEND_AL to:", (lbse_address, lbse_port))

    data, address = udpc.recvfrom(MAX_RV_BUF_LEN)
    ver, sid, cmd, result = struct.unpack(">BHBB", data)
    if cmd == df.CMD_RESP_AL and result == df.RESULT_SUCCESS:
        print(f"Recv CMD_RESP_AL 0x{cmd} and result = {result} from engine")

    time.sleep(0.5)
    udpc.close()
    return

# @mockable('mock simulatebs_batch')
@mockable()
def simulatebs_batch(bs_mac=None, tag_mac=None, x=0, y=0, z=0, bs_height=2.5, dst_ip=None, repeat_num=5, batch_size=100, **kwargs):
    """
    批量模拟基站发送IQ数据
    
    Parameters:
    repeat_num: 总发送次数
    batch_size: 每批发送的数量，用于控制进度显示频率
    """

    dst_ip = g.e.ip() if dst_ip is None else dst_ip

    startTime = time.time()
    packetCount = 0
    
    # 计算需要多少批
    total_batches = (repeat_num + batch_size - 1) // batch_size
    
    for batch in range(total_batches):
        batch_start = batch * batch_size
        batch_end = min((batch + 1) * batch_size, repeat_num)
        batch_count = batch_end - batch_start
        
        for i in range(batch_count):
            # 为每个包生成不同的tag_mac（最后6位递增）
            current_tag_mac = f"{int(tag_mac, 16) + packetCount:012X}"
            
            # 调用原有的simulatebs函数
            simulatebs(
                bs_mac=bs_mac,
                tag_mac=current_tag_mac,
                x=x,
                y=y,
                z=z,
                bs_height=bs_height,
                dst_ip=dst_ip,
                **kwargs
            )
            
            packetCount += 1
            
            # 显示进度
            if packetCount % batch_size == 0:
                print(f"Sent {packetCount}/{repeat_num} packets...")
                time.sleep(0.1)  # 小批量间隔，避免过于密集
    
    totalTime = time.time() - startTime
    print(f"Total send [{packetCount}] IQ message in [{totalTime:.2f}] second, "
          f"average [{packetCount / totalTime:.2f}] Packets per second.")