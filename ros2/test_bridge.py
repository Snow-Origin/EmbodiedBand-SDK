"""Run from the repo root with the ROS overlay sourced. Never opens USB."""
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Imu, MagneticField
from embodiedband_ros.msg import BandStatus, EmgBlock, ImuBlock
from embodiedband import Band
import sys
sys.path.insert(0, str(Path(__file__).parent / 'embodiedband_ros/scripts'))
from bridge import Bridge, sample_header
from dataclasses import replace
from std_msgs.msg import Header


class ReplayTest(unittest.TestCase):
    def test_reject_wrong_or_unknown_hand_before_stream(self):
        rclpy.init(args=["--ros-args", "-p", "port:=mock", "-p", "side:=left"])
        self.addCleanup(rclpy.try_shutdown)
        node = Bridge()
        self.addCleanup(node.destroy_node)
        with patch.object(Band, "connect") as connect:
            session = connect.return_value
            for hand in ("right", "unassigned", "unknown"):
                session.query_info.return_value.hand = hand
                with self.assertRaisesRegex(ValueError, "Requested left"):
                    node.run()
            session.stream.assert_not_called()

    def test_wireless_sources(self):
        from embodiedband import DeviceInfo, TRANSPORTS
        for name in TRANSPORTS:
            with self.subTest(name=name):
                port = "mock" if name in ("usb", "esp_now", "ble_dongle") else None
                address = "02:00:00:00:00:01" if name != "usb" else None
                args = ["--ros-args", "-p", "transport:="+name]
                if port:
                    args.extend(["-p", "port:="+port])
                if address:
                    args.extend(["-p", "address:="+address])
                rclpy.init(args=args)
                try:
                    node = Bridge()
                    try:
                        with patch.object(Band, "connect") as connect, patch.object(node.output, "status") as status:
                            session = connect.return_value
                            session.query_info.return_value = DeviceInfo(port or "", "", hand="left")
                            replay = Band.replay("samples/session-01.hex")
                            session.stream.return_value = list(replay.stream())
                            session.health.return_value = replay.health()
                            node.run()
                            connect.assert_called_once_with(transport=name, port=port, address=address)
                            self.assertEqual(status.publish.call_args.args[0].source, name)
                    finally:
                        node.destroy_node()
                finally:
                    rclpy.try_shutdown()

    def test_dual_launch_selection(self):
        import runpy
        from launch import LaunchContext
        path = Path(__file__).parent/"embodiedband_ros/launch/dual.launch.py"
        make_nodes = runpy.run_path(str(path))["nodes"]
        def select(**settings):
            context = LaunchContext()
            for side in ("left", "right"):
                for key in ("transport", "address", "port"):
                    context.launch_configurations[side+"_"+key] = ""
            context.launch_configurations["transport"] = "usb"
            context.launch_configurations.update(settings)
            return make_nodes(context)
        self.assertEqual(len(select(left_port="A", right_port="B")), 2)
        for rejected in (dict(left_transport="ble", right_transport="ble"),
                         dict(left_transport="usb", right_transport="wifi"),
                         dict(left_port="A", right_port="A"),
                         dict(transport="wifi", left_address="020000000001",
                              right_address="02:00:00:00:00:01")):
            with self.assertRaises(ValueError):
                select(**rejected)

    def test_wrap(self):
        _, b = Band.replay("samples/session-01.hex").stream()
        receipt = Header()
        self.assertIs(sample_header(receipt, b, 0), receipt)
        b = replace(b, device_time_us=(50,), mag_time_us=(2**32 - 50,),
                    host_time_us=(1_000_100,), time_flags=(7,))
        stamp = sample_header(receipt, b, 0, magnetic=True).stamp
        self.assertEqual((stamp.sec, stamp.nanosec), (1, 0))

    def test_topics(self):
        rclpy.init()
        self.addCleanup(rclpy.try_shutdown)
        node = rclpy.create_node("verify_xj002")
        self.addCleanup(node.destroy_node)
        data = {}
        qos = QoSProfile(depth=64, reliability=ReliabilityPolicy.BEST_EFFORT)
        for name, cls in [("emg", EmgBlock), ("imu_raw", ImuBlock), ("imu", Imu),
                          ("magnetic_field", MagneticField), ("status", BandStatus)]:
            data[name] = []
            node.create_subscription(cls, "/xj002/left/" + name, data[name].append, qos)
        with tempfile.TemporaryDirectory() as folder:
            # Mark exactly one magnetic reading fresh in the synthetic v6 packet.
            lines = Path("samples/session-01.hex").read_text().splitlines()
            imu = bytearray.fromhex(lines[1])
            self.assertEqual(imu[28:31], bytes([187, 6, 32]))
            imu[28 + 14 + 28 * 10 + 8] = 7
            path = Path(folder) / "fresh.hex"
            path.write_text(lines[0] + "\n" + imu.hex() + "\n")
            cmd = ["ros2", "run", "embodiedband_ros", "bridge", "--ros-args",
                   "-p", "side:=left", "-p", "replay:=" + str(path)]
            with subprocess.Popen(cmd) as process:
                end = time.monotonic() + 20
                while process.poll() is None and time.monotonic() < end:
                    rclpy.spin_once(node, timeout_sec=0.1)
                if process.poll() is None:
                    process.kill()
                self.assertEqual(process.wait(), 0)
        emg, = data["emg"]
        self.assertEqual((emg.first_seq, len(emg.codes), emg.codes[0]), (100, 256, -8))
        self.assertEqual(emg.electrode_ids[2], 14)
        self.assertFalse(len(emg.host_time_us))
        raw, = data["imu_raw"]
        self.assertEqual((raw.seq, len(raw.codes), raw.time_flags[0]), (200, 90, 7))
        self.assertEqual(len(data["imu"]), 10)
        self.assertEqual(data["imu"][0].orientation_covariance[0], -1)
        self.assertAlmostEqual(data["imu"][0].linear_acceleration.x, 0.000488 * 9.80665)
        field, = data["magnetic_field"]
        self.assertAlmostEqual(field.magnetic_field.x, 1.05e-6, places=12)
        status = data["status"][-1]
        self.assertEqual((status.source, status.hand, status.emg_samples, status.imu_samples),
                         ("replay", "unknown", 16, 10))


if __name__ == "__main__":
    unittest.main()
