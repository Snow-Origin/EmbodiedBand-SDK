"""Offline transport integration. All radio and serial peers are synthetic."""
import asyncio
import socket
import threading
import json
from pathlib import Path
import struct
import types
from embodiedband import _wifi, _ble
import unittest
from unittest.mock import patch

from embodiedband import Band, TRANSPORTS, discover
from embodiedband._radio import Fragments, Receiver
from embodiedband.usb import command, _emg_blocks
from test_usb import DEVICE, frame, raw

ROOT = Path(__file__).resolve().parents[3]
DATA = {k: {name: bytes.fromhex(value) for name, value in cases.items()}
        for k, cases in json.loads((ROOT/"samples/protocol.json").read_text()).items()}
BLE = bytes.fromhex("020000000002")
GW = bytes.fromhex("020000000003")
IMU = bytes.fromhex((ROOT/"samples/session-01.hex").read_text().splitlines()[1])[28:]
SYNC = struct.pack("<BBBHq", 221, 1, 64, 7, 100000)


class CodecTests(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(TRANSPORTS, ("usb", "ble", "wifi", "ble_dongle", "esp_now"))
        self.assertEqual(Band.connect(port="COM1").transport, "usb")
        for invalid in (dict(transport="other"), dict(transport="wifi", port="COM1"),
                        dict(transport="ble", address="000000000000"),
                        dict(transport="esp_now", address=DEVICE.hex()),
                        dict(transport="ble_dongle", port="COM1")):
            with self.assertRaises(ValueError):
                Band.connect(**invalid)

    def test_er_and_order(self):
        er = DATA["wifi"]["udp_3333"]
        self.assertEqual(_emg_blocks(er)[0].values[0], tuple(range(-8, 8)))
        with self.assertRaises(ValueError):
            _emg_blocks(er[:-1] + bytes([er[-1] ^ 1]))
        sent = []
        rx = Receiver(sent.append)
        self.assertEqual(rx.feed(1, raw(65534), 0)[0].seq, 65534)
        self.assertEqual(rx.feed(1, raw(1), .01), [])
        self.assertEqual(sent, [bytes.fromhex("ee 01 01 ff ff 00 00 55")])
        self.assertEqual(rx.feed(1, raw(65534), .02), [])
        blocks = rx.feed(1, raw(65535) + raw(0), .03)
        self.assertEqual([b.seq for b in blocks], [65535, 1])
        self.assertFalse(any(b.gap_before for b in blocks))
        self.assertEqual(rx.feed(1, raw(3), .04), [])
        self.assertTrue(rx.flush(.3)[0].gap_before)

    def test_large_emg_gap_requests_only_recent_tail(self):
        for previous, missing in ((10, 286), (65400, 308), (1, 201)):
            with self.subTest(previous=previous, missing=missing):
                sent = []
                rx = Receiver(sent.append)
                rx.feed(1, raw(previous), 0)
                current = (previous + missing + 1) & 65535
                first = (current - 200) & 65535
                self.assertEqual(rx.feed(1, raw(current), .01), [])
                self.assertEqual(sent, [struct.pack("<BBBHHB", 238, 1, 1, first,
                                                    (current - 1) & 65535, 85)])
                # A delayed reply can span wrap. Never fill the unrecovered prefix.
                for i in range(0, 200, 20):
                    data = b"".join(raw((first+j) & 65535) for j in range(i, i+20))
                    self.assertEqual(rx.feed(1, data, .04), [])
                blocks = rx.flush(.1)
                self.assertEqual(len(sent), 1)
                self.assertEqual([b.seq for b in blocks if b.gap_before], [first])
                self.assertEqual(sum(len(b.values) for b in blocks), 201)
                self.assertEqual(blocks[-1].seq, current)
                self.assertEqual(rx.feed(1, raw(first), .2), [])

    def test_large_emg_gap_without_retransmission(self):
        rx = Receiver(lambda request: None)
        rx.feed(1, raw(0), 0)
        self.assertEqual(rx.feed(1, raw(309), .01), [])
        self.assertEqual(rx.flush(.08), [])
        self.assertTrue(rx.flush(.1)[0].gap_before)
        # BLE has no NACK and never waits for one.
        rx = Receiver()
        rx.feed(1, raw(0), 0)
        self.assertTrue(rx.feed(1, raw(309), .01)[0].gap_before)

    def test_imu_duplicate_and_bad_crc(self):
        rx = Receiver()
        self.assertEqual(len(rx.feed(2, IMU, 1)), 1)
        self.assertFalse(rx.feed(2, IMU, 2))
        self.assertFalse(rx.feed(1, DATA["wifi"]["udp_3333"][:-1], 3))
        self.assertEqual(rx.rejected, 1)

    def test_ble_fragments(self):
        data = DATA["ble"]
        rx = Fragments(10)
        first, tail = data["notify_F2_0"], data["notify_F2_1"]
        self.assertIsNone(rx.feed(1, first, 0))
        with self.assertRaises(ValueError):
            rx.feed(1, tail, .51)
        self.assertIsNone(rx.feed(1, first, 1))
        with self.assertRaises(ValueError):
            rx.feed(1, tail[:-1] + bytes([tail[-1] ^ 1]), 1.1)
        with self.assertRaises(ValueError):
            rx.feed(1, tail, 1.2)


class Port:
    def __init__(self, mode):
        self.mode = mode
        self.peer = BLE if mode == 1 else DEVICE
        self.sent = []
        self.buf = bytearray()
        self.closed = False

    def write(self, wire):
        self.sent.append(wire)
        stream, mac, body = wire[5], wire[6:12], wire[14:]
        if body.startswith(b"DGM1"):
            self.buf.extend(frame(4, body[:8] + bytes([self.mode, 0]), GW))
        elif body.startswith(b"BLP1") and self.mode == 1:
            self.buf.extend(frame(4, body[:8] + b"\0" + GW + BLE, GW))
        elif stream == 4 and not body:
            self.buf.extend(frame(4, b"\1\2" + bytes(62), GW))
            self.buf.extend(frame(4, b"\1\1" + bytes(62), self.peer))
        elif body.startswith(b"BLEI"):
            self.buf.extend(frame(4, b"BLI1" + body[4:] + DATA["ble"]["read_04"], self.peer))
        elif stream == 14:
            self.buf.extend(frame(14, body + DATA["ble"]["read_0A"], self.peer))
        return len(wire)

    def samples(self):
        self.buf.extend(frame(1, raw(99), GW))
        for stream, data in [(3, SYNC), (1, DATA["wifi"]["udp_3333"]), (2, IMU)]:
            self.buf.extend(frame(stream, data, self.peer))

    @property
    def in_waiting(self):
        return len(self.buf)

    def read(self, count):
        data = self.buf[:min(83, count)]
        del self.buf[:len(data)]
        return bytes(data)

    def close(self):
        self.closed = True


class GatewayTests(unittest.TestCase):
    def test_gateways(self):
        for mode, name in [(1, "ble_dongle"), (2, "esp_now")]:
            port = Port(mode)
            with patch("serial.Serial", return_value=port):
                with Band.connect(transport=name, port="TEST", address=port.peer.hex()) as band:
                    self.assertEqual(band.query_info().hand, "left")
                    port.samples()
                    stream = band.stream(sync=True)
                    self.assertEqual([next(stream).kind for _ in range(2)], ["emg", "imu"])
                    stream.close()
                    self.assertTrue(any(w[5] == 3 and w[14:17] == b"\xdd\x01\x41" for w in port.sent))
            self.assertTrue(port.closed)
            self.assertIn(command(7, port.peer, b"\1\1"), port.sent)
            self.assertEqual(port.sent[-1], command(7, port.peer, b"\1\2"))

    def test_discovery_does_not_claim(self):
        for mode, name in [(1, "ble_dongle"), (2, "esp_now")]:
            port = Port(mode)
            with patch("serial.Serial", return_value=port):
                info, = discover("TEST", transport=name, timeout=.05)
            self.assertEqual((info.device_id, info.transport), (port.peer.hex(), name))
            self.assertTrue(port.closed)
            self.assertTrue(all(w[5] == 4 for w in port.sent))

    def test_wrong_pairing(self):
        port = Port(1)
        with patch("serial.Serial", return_value=port), self.assertRaises(ConnectionError):
            with Band.connect(transport="ble_dongle", address=DEVICE.hex(), port="TEST"):
                self.fail("Wrong paired BLE address")
        self.assertTrue(port.closed)
        self.assertFalse(any(w[5] == 7 for w in port.sent))

    def test_no_mode_switch(self):
        port = Port(1)
        with patch("serial.Serial", return_value=port), self.assertRaises(ConnectionError):
            with Band.connect(transport="esp_now", address=DEVICE.hex(), port="TEST"):
                self.fail("Wrong gateway")
        self.assertTrue(port.closed)
        self.assertFalse(any(w[5] == 7 for w in port.sent))
        self.assertTrue(all(w[22] == 0 for w in port.sent if w[14:18] == b"DGM1"))


class DirectTests(unittest.TestCase):
    def test_loopback_wifi(self):
        # No production ports, broadcast, hardware or external interfaces.
        endpoints = {}
        def bind(port):
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("127.0.0.1", 0))
            endpoints[port] = sock.getsockname()
            if port == 3399:
                server.sendto(b"EMG_DEVICE_V2|020000000009", endpoints[3399])
                server.sendto(DATA["wifi"]["announcement"], endpoints[3399])
            return sock

        seen = []
        def firmware():
            reply, addr = server.recvfrom(64)
            seen.append(reply)
            query, peer = server.recvfrom(64)
            seen.append(query[:4]+query[8:])
            server.sendto(query[:8]+DATA["ble"]["read_0A"], peer)

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
            server.bind(("127.0.0.1", 0))
            server.settimeout(2)
            with patch.object(_wifi, "_bind", bind), patch.object(_wifi, "CONTROL", server.getsockname()[1]):
                self.assertEqual(len(discover(transport="wifi", timeout=.05)), 2)
                thread = threading.Thread(target=firmware, daemon=True)
                thread.start()
                with Band.connect(transport="wifi", address=DEVICE.hex()) as band:
                    self.assertEqual(band.query_info().hand_code, 28)
                    thread.join(2)
                    self.assertEqual(seen, [b"EMG_HOST_V1", b"XJHC"+DEVICE])
                    for port, data in ((3399, DATA["wifi"]["announcement"]), (3340, SYNC),
                                       (3333, DATA["wifi"]["udp_3333"]), (3334, IMU)):
                        server.sendto(data, endpoints[port])
                    # Separate UDP sockets have no shared arrival order. Keep draining
                    # after both samples so a later sync datagram is also answered.
                    blocks = list(band.stream(sync=True, seconds=.25))
                    self.assertCountEqual([b.kind for b in blocks], ["emg", "imu"])
                    replies = [server.recvfrom(64)[0], server.recvfrom(64)[0]]
                    self.assertIn(b"EMG_HOST_V1", replies)
                    self.assertTrue(any(r.startswith(b"\xdd\1A") for r in replies))
                self.assertFalse(band._radio.sockets)

    def test_ble_session(self):
        calls = []
        class Scanner:
            @staticmethod
            async def discover(**kwargs):
                calls.append(kwargs["service_uuids"])
                return [types.SimpleNamespace(address="02:00:00:00:00:02")]

        class Client:
            is_connected = True
            def __init__(self, device, timeout):
                self.services = self
                self.callbacks = {}

            def get_characteristic(self, char):
                return char

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                calls.append("closed")

            async def start_notify(self, char, callback):
                self.callbacks[char] = callback

            async def read_gatt_char(self, char):
                if char == _ble.uuid(10):
                    return DATA["ble"]["read_0A"]
                if len(self.callbacks) == 3:
                    asyncio.get_running_loop().call_later(.02, self.emit)
                return DATA["ble"]["read_04"]

            def emit(self):
                self.callbacks[_ble.uuid(5)](None, SYNC)
                for name, data in DATA["ble"].items():
                    if name.startswith("notify"):
                        self.callbacks[_ble.uuid(2 if "F2" in name else 3)](None, data)

            async def write_gatt_char(self, char, data, response):
                calls.append((char, data[:3], response))

        backend = types.SimpleNamespace(BleakScanner=Scanner, BleakClient=Client)
        with patch.object(_ble, "_backend", return_value=backend):
            found, = discover(transport="ble")
            with Band.connect(transport="ble", address=found.device_id) as band:
                info = band.query_info()
                self.assertEqual((info.device_id, info.factory_id), (BLE.hex(), DEVICE.hex()))
                stream = band.stream(sync=True)
                self.assertEqual([len(next(stream).values) for _ in range(2)], [16, 20])
                stream.close()
            self.assertIn((_ble.uuid(5), b"\xdd\1A", False), calls)
            self.assertEqual(calls[-1], "closed")
            self.assertFalse(band._radio.worker.is_alive())
