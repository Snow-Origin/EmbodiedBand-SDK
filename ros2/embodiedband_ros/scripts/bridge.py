#!/usr/bin/env python3
"""One live band, one replay or two Wi-Fi bands sharing a UDP listener."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Imu, MagneticField
from std_msgs.msg import Header

from embodiedband import Band, DeviceInfo, open_pair, v168
from embodiedband_ros.msg import BandStatus, EmgBlock, ImuBlock


def sample_header(receipt, block, i, magnetic=False):
    # Clock alignment is in system time. Without it, retain the receipt timestamp.
    if not block.host_time_us or not block.time_flags[i] & 1:
        return receipt
    us = block.host_time_us[i]
    if magnetic:
        delta = block.mag_time_us[i] - block.device_time_us[i]
        us += (delta + 2**31) % 2**32 - 2**31
    return Header(stamp=Time(nanoseconds=us * 1000).to_msg(), frame_id=receipt.frame_id)


class Topics:
    def __init__(self, node, side, source):
        self.node = node
        self.source = source
        self.frame = "xj002_" + side
        prefix = "xj002/" + side + "/"
        qos = QoSProfile(depth=64, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.emg = node.create_publisher(EmgBlock, prefix + "emg", qos)
        self.raw = node.create_publisher(ImuBlock, prefix + "imu_raw", qos)
        self.imu = node.create_publisher(Imu, prefix + "imu", qos)
        self.mag = node.create_publisher(MagneticField, prefix + "magnetic_field", qos)
        self.status = node.create_publisher(BandStatus, prefix + "status", 5)
        self.last_mag = None

    def header(self):
        return Header(stamp=self.node.get_clock().now().to_msg(), frame_id=self.frame)

    def publish_block(self, b):
        header = self.header()
        common = dict(header=header, gap_before=b.gap_before, sync_source=b.sync_source,
                      device_time_us=list(b.device_time_us), host_time_us=list(b.host_time_us),
                      sync_rtt_us=b.sync_rtt_us if b.sync_rtt_us is not None else -1,
                      codes=[x for row in b.values for x in row])
        if b.kind == "emg":
            self.emg.publish(EmgBlock(**common, first_seq=b.seq, status_hex=list(b.status),
                                      electrode_ids=list(v168.ELECTRODES)))
            return
        self.raw.publish(ImuBlock(**common, seq=b.seq, time_flags=list(b.time_flags),
                                  mag_time_us=list(b.mag_time_us)))
        for i, row in enumerate(b.values):
            a, g, m = v168.imu_si(row)
            imu = Imu(header=sample_header(header, b, i))
            imu.orientation_covariance[0] = -1.0
            imu.linear_acceleration.x, imu.linear_acceleration.y, imu.linear_acceleration.z = a
            imu.angular_velocity.x, imu.angular_velocity.y, imu.angular_velocity.z = g
            self.imu.publish(imu)
            # A valid timestamp alone does not imply a fresh measurement.
            if b.time_flags[i] & 6 == 6 and b.mag_time_us[i] != self.last_mag:
                field = MagneticField(header=sample_header(header, b, i, magnetic=True))
                field.magnetic_field.x, field.magnetic_field.y, field.magnetic_field.z = m
                self.mag.publish(field)
                self.last_mag = b.mag_time_us[i]

    def publish_status(self, info, report):
        msg = BandStatus(header=self.header(), source=self.source,
                         hand=info.hand, firmware=info.firmware or "",
                         battery_mv=info.battery_mv if info.battery_mv is not None else -1,
                         battery_percent=float(info.battery_percent if info.battery_percent is not None else -1),
                         complete=report["complete"], rejected=report["rejected"])
        for name in ("emg", "imu"):
            for key in ("samples", "gaps", "state"):
                setattr(msg, name + "_" + key, report[name][key])
            setattr(msg, name + "_aligned", report[name]["aligned_samples"])
        self.status.publish(msg)


class Bridge(Node):
    def __init__(self):
        super().__init__("xj002_bridge")
        self.transport = self.declare_parameter("transport", "usb").value
        self.address = self.declare_parameter("address", "").value
        self.port = self.declare_parameter("port", "").value
        self.replay = self.declare_parameter("replay", "").value
        self.side = self.declare_parameter("side", "single").value
        self.delay = self.declare_parameter("replay_delay", 2.0).value
        self.sync = self.declare_parameter("sync", True).value
        if self.replay and (self.port or self.address or self.transport != "usb"):
            raise ValueError("Replay cannot be combined with live connection settings")
        if self.side not in ("left", "right", "single"):
            raise ValueError("side must be left, right or single")
        if self.get_parameter("use_sim_time").value:
            raise ValueError("Live sessions and replay use host time. Disable use_sim_time.")
        self.pair = {side: self.declare_parameter(side+"_address", "").value
                     for side in ("left", "right")}
        if any(self.pair.values()):
            if (not all(self.pair.values()) or self.transport != "wifi" or self.address
                    or self.port or self.replay or self.side != "single"):
                raise ValueError("Specify transport=wifi and both wristband addresses only")
            self.outputs = {side: Topics(self, side, "wifi") for side in self.pair}
        else:
            self.output = Topics(self, self.side, "replay" if self.replay else self.transport)

    def pump(self, band, info, topics, stop=None):
        next_status = 0
        for block in band.stream(sync=self.sync and not self.replay, stop=stop):
            if not rclpy.ok():
                return
            topics.publish_block(block)
            if block.battery_mv is not None:
                info.battery_mv = block.battery_mv
                info.battery_percent = block.battery_percent
            if time.monotonic() >= next_status:
                topics.publish_status(info, band.health())
                next_status = time.monotonic()+1
            if stop is None:
                rclpy.spin_once(self, timeout_sec=0)

    def run_pair(self):
        targets = [DeviceInfo("", address, side, transport="wifi")
                   for side, address in self.pair.items()]
        stop = Event()

        def publish(side, band, info):
            try:
                self.pump(band, info, self.outputs[side], stop)
            except OSError as exc:
                if rclpy.ok():
                    report = band.health()
                    report["complete"] = False
                    self.outputs[side].publish_status(info, report)
                    self.get_logger().error(f"{side} Wi-Fi stopped: {exc}")
                raise

        with open_pair(*targets) as devices, ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(publish, side, *args) for side, args in devices.items()]
            try:
                while rclpy.ok() and not all(job.done() for job in jobs):
                    rclpy.spin_once(self, timeout_sec=.05)
                if rclpy.ok():
                    for job in jobs:
                        job.result()
            finally:
                stop.set()

    def run(self):
        if any(self.pair.values()):
            return self.run_pair()
        if self.replay:
            band = Band.replay(self.replay)
            info = DeviceInfo("", "")
            time.sleep(self.delay)  # Let subscribers discover a one-shot replay.
        else:
            band = Band.connect(transport=self.transport, port=self.port or None,
                                address=self.address or None)
        with band:
            if not self.replay:
                info = band.query_info()
                if self.side != "single" and self.side != info.hand:
                    raise ValueError(f"Requested {self.side}, device reports {info.hand}")
            self.pump(band, info, self.output)
            if self.replay and rclpy.ok():
                self.output.publish_status(info, band.health())
                time.sleep(.3)


def main():
    rclpy.init()
    node = None
    try:
        node = Bridge()
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
