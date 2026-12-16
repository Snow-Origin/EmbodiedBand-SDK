#!/usr/bin/env python3
"""One live session or one finite replay per ROS process."""
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Imu, MagneticField
from std_msgs.msg import Header

from embodiedband import Band, DeviceInfo, v168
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
        self.frame = "xj002_" + self.side
        prefix = "xj002/" + self.side + "/"
        qos = QoSProfile(depth=64, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.emg = self.create_publisher(EmgBlock, prefix + "emg", qos)
        self.raw = self.create_publisher(ImuBlock, prefix + "imu_raw", qos)
        self.imu = self.create_publisher(Imu, prefix + "imu", qos)
        self.mag = self.create_publisher(MagneticField, prefix + "magnetic_field", qos)
        self.status = self.create_publisher(BandStatus, prefix + "status", 5)
        self.last_mag = None

    def header(self):
        return Header(stamp=self.get_clock().now().to_msg(), frame_id=self.frame)

    def publish_block(self, b):
        header = self.header()
        common = dict(header=header, gap_before=b.gap_before,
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
        msg = BandStatus(header=self.header(), source="replay" if self.replay else self.transport,
                         hand=info.hand, firmware=info.firmware or "",
                         battery_mv=info.battery_mv if info.battery_mv is not None else -1,
                         battery_percent=float(info.battery_percent if info.battery_percent is not None else -1),
                         complete=report["complete"], rejected=report["rejected"])
        for name in ("emg", "imu"):
            for key in ("samples", "gaps", "state"):
                setattr(msg, name + "_" + key, report[name][key])
            setattr(msg, name + "_aligned", report[name]["aligned_samples"])
        self.status.publish(msg)

    def run(self):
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
            next_status = 0
            for block in band.stream(sync=self.sync and not self.replay):
                if not rclpy.ok():
                    return
                self.publish_block(block)
                if block.battery_mv is not None:
                    info.battery_mv = block.battery_mv
                    info.battery_percent = block.battery_percent
                if time.monotonic() >= next_status:
                    self.publish_status(info, band.health())
                    next_status = time.monotonic() + 1
                rclpy.spin_once(self, timeout_sec=0)
            if self.replay and rclpy.ok():
                self.publish_status(info, band.health())
                time.sleep(0.3)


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
