"""Exercise two isolated replay nodes and rosbag2 without USB hardware."""
from contextlib import ExitStack
from pathlib import Path
import signal
import subprocess
import tempfile
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from embodiedband_ros.msg import EmgBlock


def run(folder):
    bag = str(Path(folder) / "pair")
    topics = {s: f"/xj002/{s}/emg" for s in ("left", "right")}
    with ExitStack() as stack:
        def start(*args):
            proc = stack.enter_context(subprocess.Popen(["ros2", *args]))
            stack.callback(lambda: proc.kill() if proc.poll() is None else None)
            return proc

        recorder = start("bag", "record", "-o", bag, "--topics", *topics.values())
        nodes = [start("run", "embodiedband_ros", "bridge", "--ros-args",
                       "-p", "replay:=" + str(Path("samples/session-01.hex").resolve()),
                       "-p", "replay_delay:=3.0", "-p", "side:=" + side,
                       "-r", "__node:=verify_" + side) for side in topics]
        for proc in nodes:
            if proc.wait(timeout=20):
                raise RuntimeError("Replay failed")
        recorder.send_signal(signal.SIGINT)
        if recorder.wait(timeout=15) not in (0, -signal.SIGINT, 130):
            raise RuntimeError("Recording failed")
        rclpy.init()
        stack.callback(rclpy.try_shutdown)
        node = rclpy.create_node("verify_bag")
        stack.callback(node.destroy_node)
        received = {s: [] for s in topics}
        for side, topic in topics.items():
            node.create_subscription(EmgBlock, topic, received[side].append, qos_profile_sensor_data)
        player = start("bag", "play", bag, "--delay", "2", "--disable-keyboard-controls")
        end = time.monotonic() + 20
        while player.poll() is None and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.1)
        if player.wait(timeout=3):
            raise RuntimeError("Playback failed")
        for side, blocks in received.items():
            block, = blocks
            assert block.header.frame_id == "xj002_" + side
            assert block.first_seq == 100 and block.device_time_us[0] == 100000
            assert len(block.codes) == 256 and block.codes[0] == -8
        print("Verified left and right EMG blocks after rosbag2 recording and playback")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(folder)
