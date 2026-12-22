"""End-to-end local UDP firmware peer -> ROS bridge -> ROS subscriber. Run in isolation."""
from contextlib import ExitStack
import json
from tempfile import TemporaryDirectory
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


class Peer:
    def __init__(self, index, stack, ptp):
        self.ptp = ptp
        self.index = index
        self.mac = bytes.fromhex(f"02000000000{index+1}")
        self.sock = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        self.sock.bind((f"127.0.0.{index+1}", 3335))
        self.sock.setblocking(False)
        self.active = False
        cases = json.loads(Path("samples/protocol.json").read_text())
        self.emg = bytearray.fromhex(cases["wifi"]["udp_3333"])
        self.imu = bytearray.fromhex(Path("samples/session-01.hex").read_text().splitlines()[1])[28:]

    def send(self, data, port):
        self.sock.sendto(data, ("127.0.0.1", port))

    def tick(self, k):
        if k % 5 == 0:
            self.send(b"EMG_DEVICE_V2|" + self.mac.hex().encode(), 3399)
        while True:
            try:
                data, src = self.sock.recvfrom(128)
            except BlockingIOError:
                break
            if data[:4] == b"XJHC" and data[8:] == self.mac:
                identity = struct.pack("<BBH", 2, 3+self.index, (28, 137)[self.index])
                self.sock.sendto(data[:8]+identity+self.mac, src)
                self.active = True
            elif data[:3] == b"\xdd\1A":
                seq, t0, t1 = struct.unpack_from("<Hqq", data, 3)
                self.send(struct.pack("<BBBH4q", 221, 1, 66, seq, t0+100, t1-t0, 100, t1+100), 3340)
        if not self.active:
            return
        stamp = 100000 + self.index*1000000 + k*20000
        if k % 5 == 0:
            if self.ptp:
                offset = 1700000000000000 - self.index*1000000
                self.send(struct.pack("<BBBH4q", 221, 1, 67, k, stamp, offset, 5000, stamp+offset), 3340)
            else:
                self.send(struct.pack("<BBBHq", 221, 1, 64, k, stamp), 3340)
        struct.pack_into("<HII", self.emg, 8, (100+16*k) % 65536, stamp, 0)
        struct.pack_into("<I", self.emg, 14, crc32(self.emg))
        struct.pack_into("<HI", self.imu, 3, (200+k) % 65536, stamp)
        struct.pack_into("<h", self.imu, 14, 10+self.index)
        for i in range(10):
            struct.pack_into("<II", self.imu, 294+9*i, stamp+1250*i, stamp+1250*i)
        self.send(self.emg, 3333)
        self.send(self.imu, 3334)


def check(mode):
    sides = ["left"] if mode == "single" else ["left", "right"]
    with ExitStack() as stack:
        peers = [Peer(i, stack, mode == "dual") for i in range(len(sides))]
        node = rclpy.create_node("verify_wifi")
        stack.callback(node.destroy_node)
        received = {}
        for side in sides:
            for name, cls in (("status", BandStatus), ("emg", EmgBlock), ("imu_raw", ImuBlock)):
                node.create_subscription(cls, "/xj002/"+side+"/"+name,
                                         lambda msg, k=(side, name): received.update({k: msg}),
                                         qos_profile_sensor_data)
        if mode == "single":
            args = ["ros2", "run", "embodiedband_ros", "bridge", "--ros-args",
                    "-p", "transport:=wifi", "-p", "address:=02:00:00:00:00:01", "-p", "side:=left"]
        elif mode == "dual":
            args = ["ros2", "launch", "embodiedband_ros", "dual.launch.py", "transport:=wifi",
                    "left_address:=02:00:00:00:00:01", "right_address:=02:00:00:00:00:02"]
        else:
            root = Path(stack.enter_context(TemporaryDirectory()))/"pair"
            args = ["python3", "examples/python/06_dual.py", "--transport", "wifi",
                    "--address", peers[1].mac.hex(), "--address", peers[0].mac.hex(),
                    "--seconds", "1", "--out", str(root)]
        with subprocess.Popen(args, start_new_session=True) as child:
            try:
                deadline = time.monotonic()+16
                index = 0
                while time.monotonic() < deadline and child.poll() is None:
                    for peer in peers:
                        peer.tick(index)
                    index += 1
                    for _ in range(8):
                        rclpy.spin_once(node, timeout_sec=0)
                    time.sleep(.02)
                    if len(received) == 3*len(sides) and all(
                            received[s, "status"].imu_aligned for s in sides):
                        break
                if mode == "record":
                    assert child.poll() == 0
                    report = json.loads((root/"session.json").read_text())
                    assert report["complete"] and report["synchronized"], report
                    for i, side in enumerate(sides):
                        assert report[side]["device_id"] == peers[i].mac.hex()
                        for name in ("emg", "imu"):
                            assert (root/side/(name+".csv")).stat().st_size > 200
                else:
                    for i, side in enumerate(sides):
                        assert received[side, "emg"].codes[0] == -8
                        assert received[side, "imu_raw"].codes[0] == 10+i
                        if mode == "dual":
                            assert received[side, "emg"].sync_source == "ptp"
                            assert received[side, "imu_raw"].sync_source == "ptp"
                        status = received[side, "status"]
                        assert status.source == "wifi" and status.hand == side
                        assert status.emg_aligned and status.imu_aligned and not status.rejected
                print("Verified Wi-Fi", mode, flush=True)
            finally:
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGINT)
                    child.wait(timeout=8)


if __name__ == "__main__":
    rclpy.init()
    try:
        for mode in ("single", "dual", "record"):
            check(mode)
    finally:
        rclpy.try_shutdown()
