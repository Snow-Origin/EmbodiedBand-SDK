"""End-to-end local UDP firmware peer -> ROS bridge -> ROS subscriber. Run in isolation."""
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import time
from zlib import crc32

import rclpy
from rclpy.qos import qos_profile_sensor_data
from embodiedband_ros.msg import BandStatus, EmgBlock, ImuBlock


def check():
    examples = json.loads(Path("samples/protocol.json").read_text())
    emg = bytearray.fromhex(examples["wifi"]["udp_3333"])
    imu = bytearray.fromhex(Path("samples/session-01.hex").read_text().splitlines()[1])[28:]
    hand = bytes.fromhex(examples["ble"]["read_0A"])
    host = "127.0.0.1"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as peer:
        peer.bind((host, 3335))
        peer.setblocking(False)
        node = rclpy.create_node("verify_wifi")
        received = {}
        for name, cls in (("status", BandStatus), ("emg", EmgBlock), ("imu_raw", ImuBlock)):
            node.create_subscription(cls, "/xj002/left/"+name,
                                     lambda msg, k=name: received.update({k: msg}),
                                     qos_profile_sensor_data)
        args = ["ros2", "run", "embodiedband_ros", "bridge", "--ros-args",
                "-p", "transport:=wifi", "-p", "address:=02:00:00:00:00:01", "-p", "side:=left"]
        with subprocess.Popen(args, start_new_session=True) as child:
            try:
                deadline = time.monotonic()+14
                active = False
                index = 0
                while time.monotonic() < deadline and child.poll() is None:
                    if not active:
                        peer.sendto(b"EMG_DEVICE_V2|020000000001", (host, 3399))
                    try:
                        data, src = peer.recvfrom(128)
                    except BlockingIOError:
                        data = b""
                    if data[:4] == b"XJHC" and data[8:] == hand[-6:]:
                        peer.sendto(data[:8]+hand, src)
                        active = True
                    if active:
                        stamp = 100000 + index*20000
                        struct.pack_into("<HII", emg, 8, (100+16*index) % 65536, stamp, 0)
                        struct.pack_into("<I", emg, 14, crc32(emg))
                        struct.pack_into("<HI", imu, 3, (200+index) % 65536, stamp)
                        for i in range(10):
                            struct.pack_into("<II", imu, 294+9*i, stamp+1250*i, stamp+1250*i)
                        peer.sendto(emg, (host, 3333))
                        peer.sendto(imu, (host, 3334))
                        index += 1
                    rclpy.spin_once(node, timeout_sec=.01)
                    time.sleep(.01)
                    if len(received) == 3 and received["status"].imu_samples:
                        break
                assert set(received) == {"emg", "imu_raw", "status"}, received.keys()
                assert received["emg"].codes[0] == -8 and len(received["imu_raw"].codes) == 90
                status = received["status"]
                assert status.source == "wifi" and status.hand == "left"
                assert status.emg_samples and status.imu_samples and not status.rejected
                print("Verified ROS 2 live bridge via synthetic UDP: hand, EMG, IMU, status")
            finally:
                node.destroy_node()
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGINT)
                    child.wait(timeout=6)


if __name__ == "__main__":
    rclpy.init()
    try:
        check()
    finally:
        rclpy.try_shutdown()
