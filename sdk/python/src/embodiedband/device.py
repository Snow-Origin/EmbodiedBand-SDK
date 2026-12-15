"""Read-only status and side queries. Hand IDs come from the device, never port order."""
from dataclasses import dataclass
from secrets import randbelow
import struct


@dataclass
class DeviceInfo:
    port: str
    device_id: str
    hand: str = "unknown"
    firmware: str | None = None
    battery_mv: int | None = None
    battery_percent: float | None = None
    vbus: bool | None = None
    emg_ready: bool | None = None
    imu_ready: bool | None = None


class Query:
    def __init__(self, port, mac):
        self.info = DeviceInfo(port, mac.hex())
        self.hand_request = b"\x01\x0d" + (randbelow(0xffffffff) + 1).to_bytes(4, "little")
        self.got_status = self.got_hand = self.got_power = False

    def accept(self, payload):
        if len(payload) == 69 and payload[:2] == b"\x01\x01":
            flags, mv = struct.unpack_from("<Bi", payload, 2)
            mac = payload[24:37].split(b"\0", 1)[0]
            if mac and mac.lower() != self.info.device_id.encode():
                raise ConnectionError("Status identity mismatch")
            version = payload[37:69].split(b"\0", 1)[0]
            if version and not all(32 <= c < 127 for c in version):
                raise ValueError("Invalid firmware version")
            self.info.firmware = version.decode("ascii") or None
            self.info.vbus = bool(flags & 8)
            self.info.emg_ready = bool(flags & 2)
            self.info.imu_ready = bool(flags & 4)
            if 0 < mv < 65535:
                self.info.battery_mv = mv
            self.got_status = True
        elif len(payload) == 7 and payload[:6] == self.hand_request:
            self.info.hand = {3: "left", 4: "right", 0: "unassigned"}.get(payload[6], "invalid")
            self.got_hand = True

    def power(self, block):
        if block.kind == "imu":
            self.got_power = True
            if block.battery_mv is not None:
                self.info.battery_mv = block.battery_mv
                self.info.battery_percent = block.battery_percent
