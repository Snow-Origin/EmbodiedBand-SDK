"""Read-only Dongle selection and directed, renewable V1.68 sessions."""
from time import monotonic

import serial

from ._radio import Radio, ble_info, token
from .device import DeviceInfo
from .usb import UP, command

ZERO = bytes(6)


def _frames(buf):
    while buf:
        pos = buf.find(b"NBU1")
        if pos < 0:
            del buf[:-3]
            return
        del buf[:pos]
        if len(buf) < UP.size:
            return
        _, version, stream, mac, _, _, _, length = UP.unpack_from(buf)
        if version != 1 or not 1 <= stream <= 14 or length > 1408:
            del buf[0]
            continue
        end = UP.size+length
        if len(buf) < end:
            return
        body = bytes(buf[UP.size:end])
        del buf[:end]
        yield stream, mac, body


class Gateway(Radio):
    def _write(self, stream, payload, target=None):
        wire = command(stream, self.mac if target is None else target, payload)
        if self.serial.write(wire) != len(wire):
            raise OSError("Incomplete Dongle write")

    def _read(self):
        self.buffer.extend(self.serial.read(min(16384, self.serial.in_waiting or 1)))
        return _frames(self.buffer)

    def probe(self, timeout, *, scanning=False):
        self.claimed = False
        self.serial = serial.Serial(self.port, 115200, timeout=.03, write_timeout=1)
        self.buffer = bytearray()
        self.ble = self.transport == "ble_dongle"
        mode = b"DGM1"+token()
        pairing = b"BLP1"+token()
        detected = paired = None
        gateway_seen = False
        found = set()
        start = monotonic()
        retry = start
        while monotonic()-start < timeout:
            if monotonic() >= retry:
                self._write(4, mode+b"\0", ZERO)
                self._write(4, pairing+bytes(13), ZERO)
                self._write(4, b"", ZERO)
                retry = monotonic()+.5
            for stream, src, body in self._read():
                if stream != 4:
                    continue
                if len(body) == 10 and body[:8] == mode and src != ZERO:
                    if body[8] != (1 if self.ble else 2) or body[9]:
                        raise ConnectionError("Wrong Dongle mode or busy. No mode change was requested.")
                    detected = src
                elif len(body) == 21 and body[:8] == pairing:
                    if (not self.ble or body[8] or src != body[9:15] or src == ZERO
                            or detected and src != detected):
                        raise ConnectionError("BLE Dongle identity or mode mismatch")
                    paired = body[15:]
                    if paired in (ZERO, b"\xff"*6):
                        raise ConnectionError("BLE Dongle has no configured wristband")
                elif len(body) in (64, 136, 168, 208):
                    if body[:2] == b"\1\2":
                        gateway_seen = True
                    elif body[:2] == b"\1\1" and src not in (ZERO, b"\xff"*6):
                        found.add(src)
            if self.ble and paired:
                if not scanning and paired != self.mac:
                    raise ConnectionError("Selected wristband differs from BLE Dongle pairing")
                return [paired]
            if not scanning and not self.ble and self.mac in found and detected:
                return [self.mac]
        if not self.ble and (detected or gateway_seen) and (scanning or self.mac in found):
            return sorted(found)
        raise TimeoutError("No matching gateway and wristband. Check mode, pairing and address.")

    def open(self):
        self.probe(4)
        self.claimed = True
        self.renew_at = self.info_at = 0
        self.epoch = self.pending = None
        self._renew()
        if self.ble:
            end = monotonic()+12
            while not self.epoch:
                self.packets()
                if monotonic() > end:
                    raise TimeoutError("No ready BLE Dongle INFO")

    def _renew(self):
        now = monotonic()
        if now >= self.renew_at:
            self._write(7, b"\1\1")
            self.renew_at = now+1
        if self.ble and now >= self.info_at:
            self.pending = token()
            self._write(4, b"BLEI"+self.pending)
            self.info_at = now+(.6 if self.epoch is None else 2)

    def packets(self):
        self._renew()
        out = []
        for stream, src, data in self._read():
            if src != self.mac:
                continue
            if stream == 4 and self.ble and self.pending and data[:8] == b"BLI1"+self.pending:
                current = ble_info(data[8:])
                if self.epoch and current != self.epoch:
                    raise ConnectionError("BLE Dongle session changed")
                self.epoch = current
                if current:
                    self.info.emg_ready = self.info.imu_ready = True
            elif stream in (1, 2, 3, 13, 14):
                out.append((stream, data))
        return out

    def request_hand(self, version, request):
        self._write(12+version, request)

    def sync(self, data):
        self._write(3, data)

    def nack(self, data):
        self._write(5, data)

    def close(self):
        if getattr(self, "serial", None) is not None:
            try:
                if self.claimed:
                    self._write(7, b"\1\2")
            finally:
                self.serial.close()
                self.serial = None


def scan(transport, port, timeout):
    gateway = Gateway(transport, port, ZERO)
    try:
        return [DeviceInfo(port, mac.hex(), transport=transport)
                for mac in gateway.probe(timeout, scanning=True)]
    finally:
        gateway.close()
