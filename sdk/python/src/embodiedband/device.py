"""Read-only status and side queries. Hand IDs come from the device, never port order."""
from dataclasses import dataclass
import re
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
    sn: str | None = None
    hand_id: int | None = None
    hand_code: int | None = None
    hand_code_stored: bool | None = None
    transport: str = "usb"
    factory_id: str | None = None


class Query:
    def __init__(self, port, mac):
        self.info = DeviceInfo(port, mac.hex())
        self.hand_request = b"\x01\x0d" + (randbelow(0xffffffff) + 1).to_bytes(4, "little")
        self.code_request = b"\x01\x0f" + self.hand_request[2:]
        self.legacy_requested = False
        self.got_status = self.got_hand = self.got_power = False

    def accept(self, payload):
        if len(payload) == 69 and payload[:2] == b"\x01\x01":
            flags, mv = struct.unpack_from("<Bi", payload, 2)
            mac = payload[24:37].split(b"\0", 1)[0]
            if mac and mac.lower() != self.info.device_id.encode():
                raise ConnectionError("Status identity mismatch")
            sn, end, _ = payload[7:24].partition(b"\0")
            valid = re.fullmatch(rb"02[0-9]{2}(?:0[1-9]|[1-4][0-9]|5[0-3])[0-9]{4,5}", sn)
            self.info.sn = (sn.decode("ascii") if mac and end and valid and int(sn[6:]) else None)
            self.info.hand_code_stored = bool(flags & 0x80)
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
        elif payload[:6] == self.code_request:
            if len(payload) != 16 or payload[6] != 2 or payload[10:].hex() != self.info.device_id:
                raise ConnectionError("Invalid hand-code reply or factory address")
            side, code = struct.unpack_from("<BH", payload, 7)
            if {0: 0, 3: 0x1c, 4: 0x89, 255: 0}.get(side) != code:
                raise ConnectionError("Hand ID and code disagree")
            if self.got_hand and side != self.info.hand_id:
                raise ConnectionError("Conflicting hand replies")
            self.info.hand_code = code
            self._set_hand(side)
        elif self.legacy_requested and len(payload) == 7 and payload[:6] == self.hand_request:
            if self.got_hand and payload[6] != self.info.hand_id:
                raise ConnectionError("Conflicting hand replies")
            self._set_hand(payload[6])

    def _set_hand(self, side):
        self.info.hand_id = side
        self.info.hand = {3: "left", 4: "right", 0: "unassigned"}.get(side, "invalid")
        self.got_hand = True

    def power(self, block):
        if block.kind == "imu":
            self.got_power = True
            if block.battery_mv is not None:
                self.info.battery_mv = block.battery_mv
                self.info.battery_percent = block.battery_percent
