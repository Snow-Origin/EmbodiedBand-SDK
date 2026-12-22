"""Common V1.68 radio payloads, identity checks and bounded loss recovery."""
from dataclasses import replace
import re
import secrets
import struct
from time import monotonic
from zlib import crc32

from .device import DeviceInfo
from .usb import _emg_blocks, _imu_block

TRANSPORTS = ("usb", "ble", "wifi", "ble_dongle", "esp_now")


def address_bytes(address):
    if not isinstance(address, str) or not re.fullmatch(
            r"[0-9a-fA-F]{2}([:-]?)[0-9a-fA-F]{2}(?:\1[0-9a-fA-F]{2}){4}", address):
        raise ValueError("Select the wristband address (12 hex digits)")
    mac = bytes.fromhex(address.replace(":", "").replace("-", ""))
    if mac in (bytes(6), b"\xff"*6):
        raise ValueError("Invalid wristband address")
    return mac


def token():
    return (secrets.randbelow(0xffffffff)+1).to_bytes(4, "little")


def identity(info, body, version):
    if len(body) != (10 if version == 2 else 8) or body[0] != version:
        raise ConnectionError("Unexpected hand reply format")
    side = body[1]
    code = int.from_bytes(body[2:4], "little") if version == 2 else None
    codes = {0: 0, 3: 28, 4: 137, 255: 0}
    factory = body[-6:]
    if (side not in codes or code is not None and codes[side] != code
            or factory == bytes(6) or factory[0] & 1):
        raise ConnectionError("Invalid hand identity")
    if info.factory_id and (info.factory_id != factory.hex() or info.hand_id != side):
        raise ConnectionError("Wristband identity changed")
    info.hand_id, info.hand_code, info.factory_id = side, code, factory.hex()
    info.hand = {0: "unassigned", 3: "left", 4: "right", 255: "invalid"}[side]


def ble_info(data):
    if len(data) != 48 or data[:4] != b"R6F2":
        raise ConnectionError("Expected live V1.68 R6F2 BLE INFO")
    rate, mtu, octets, tx, _, phy, flags, channels, version, epoch = struct.unpack_from("<I4H4BI", data, 4)
    if (flags & 128 or channels != 16 or rate not in (500, 1000, 2000, 4000)
            or version not in (10, 11)):
        raise ConnectionError("Unsupported BLE configuration or replay mode")
    if (flags & 31 == 31 and epoch and mtu >= 247 and octets >= 251
            and phy in (1, 2) and tx >= (1060 if phy == 2 else 2120)):
        return epoch, version
    return None


class Fragments:
    def __init__(self, version):
        self.version = version
        self.parts = {}

    def feed(self, stream, data, now):
        old = self.parts.pop(stream, None)
        if stream == 2 and data[:1] == b"\xbb" and len(data) <= 244:
            return self._imu(data)
        if not 13 <= len(data) <= 244:
            raise ValueError("Invalid BLE notification length")
        magic, index, seq, size, offset, crc = struct.unpack_from("<BBHHHI", data)
        if (magic != 0xf1+stream or offset != index*232 or offset >= size
                or not (10 <= size <= 904 if stream == 1 else 245 <= size <= 761)
                or len(data)-12 != min(size-offset, 232)):
            raise ValueError("Invalid fragment header")
        key = (seq, size, crc)
        if index == 0:
            start, block = now, bytearray()
        elif not old or old[0] != key or len(old[2]) != offset or not 0 <= now-old[1] <= .5:
            raise ValueError("Late or out-of-order BLE fragment")
        else:
            _, start, block = old
        block.extend(data[12:])
        if len(block) < size:
            self.parts[stream] = key, start, block
            return None
        if crc32(block) != crc or struct.unpack_from("<H", block, stream+1)[0] != seq:
            raise ValueError("BLE fragment CRC or sequence mismatch")
        if stream == 1:
            return b"R6F2" + block + struct.pack("<I", crc)
        return self._imu(bytes(block))

    def _imu(self, data):
        if len(data) < 10 or data[9] != 20 or data[1] not in (self.version, self.version-2, self.version-4):
            raise ValueError("BLE IMU does not match INFO")
        return data


class Receiver:
    """Reorder EMG by sample sequence. Suppress stale copies across u16 wrap."""
    def __init__(self, nack=None):
        self.nack = nack
        self.next = {}
        self.waiting = {}
        self.requested = None
        self.rejected = 0

    def feed(self, stream, data, now):
        try:
            if stream == 2:
                block = _imu_block(data)
                delta = (block.seq - self.next.get(2, block.seq)) & 65535
                if delta >= 32768:
                    return []
                self.next[2] = (block.seq+1) & 65535
                return [replace(block, gap_before=bool(delta))]
            blocks = _emg_blocks(data)
        except ValueError:
            self.rejected += 1
            return []
        result = []
        for block in blocks:
            expected = self.next.setdefault(1, block.seq)
            delta = (block.seq - expected) & 65535
            if delta >= 32768:
                if 65536-delta >= len(block.values):
                    continue
                block = self._trim(block, 65536-delta)
            self.waiting.setdefault(block.seq, (now, block))
            result.extend(self.flush(now))
        return result

    @staticmethod
    def _trim(block, skip):
        return replace(block, seq=(block.seq+skip) & 65535, values=block.values[skip:],
                       status=block.status[skip:], device_time_us=block.device_time_us[skip:],
                       host_time_us=block.host_time_us[skip:])

    def flush(self, now):
        result = []
        while self.waiting:
            expected = self.next[1]
            seq = min(self.waiting, key=lambda n: (n-expected) & 65535)
            delta = (seq-expected) & 65535
            if (self.nack and delta and len(self.waiting) < 200
                    and now-min(t for t, _ in self.waiting.values()) < .08):
                if self.requested != expected:
                    # The limit applies to the request, not the gap. Keep the
                    # delivery cursor unchanged so a lost prefix stays visible.
                    first = (seq - min(delta, 200)) & 65535
                    self.nack(struct.pack("<BBBHHB", 238, 1, 1, first, (seq-1) & 65535, 85))
                    self.requested = expected
                break
            _, block = self.waiting.pop(seq)
            result.append(replace(block, gap_before=bool(delta)))
            self.next[1] = end = (seq+len(block.values)) & 65535
            self.requested = None
            for key in list(self.waiting):
                skip = (end-key) & 65535
                if 0 < skip < 32768:
                    t, partial = self.waiting.pop(key)
                    if skip < len(partial.values):
                        self.waiting.setdefault(end, (t, self._trim(partial, skip)))
        return result


class Radio:
    def __init__(self, transport, port, mac):
        self.transport, self.port, self.mac = transport, port, mac
        self.info = DeviceInfo(port or "", mac.hex(), transport=transport)
        self.receiver = Receiver(self.nack if transport in ("wifi", "esp_now") else None)
        self.rejected = 0

    def query(self):
        # BLE reads the characteristic during connection. Other links use a token.
        if self.info.hand_id is not None or self.transport == "ble":
            return self.info
        for version in (2, 1):
            request = token()
            self.request_hand(version, request)
            deadline = monotonic() + .7
            while monotonic() < deadline:
                for stream, payload in self.packets():
                    if stream == 12+version and payload[:4] == request:
                        identity(self.info, payload[4:], version)
                        return self.info
        return self.info

    def read(self, clock):
        blocks = []
        for stream, payload in self.packets():
            if stream == 3 and clock:
                reply = clock.handle(payload)
                if reply:
                    self.sync(reply)
            elif stream in (1, 2):
                blocks.extend(self.receiver.feed(stream, payload, monotonic()))
        blocks.extend(self.receiver.flush(monotonic()))
        return blocks


def link(transport, port, mac):
    if transport == "ble":
        from ._ble import Ble
        return Ble(transport, port, mac)
    if transport == "wifi":
        from ._wifi import Wifi
        return Wifi(transport, port, mac)
    from ._gateway import Gateway
    return Gateway(transport, port, mac)
