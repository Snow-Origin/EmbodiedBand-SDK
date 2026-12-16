"""Two loopback peers on distinct IPs, one set of host ports, no physical devices."""
import csv
from contextlib import ExitStack
import json
from pathlib import Path
from select import select
import socket
import struct
import tempfile
from threading import Event, Thread
from time import monotonic
import unittest
from unittest.mock import patch

from embodiedband import DeviceInfo, open_pair, record_pair
from embodiedband import _wifi
from test_usb import raw

STA = [bytes.fromhex("020000000001"), bytes.fromhex("020000000002")]
IMU = bytes.fromhex((Path(__file__).resolve().parents[3]/"samples/session-01.hex")
                    .read_text().splitlines()[1])[28:]


def device(index):
    return DeviceInfo("", STA[index].hex(), transport="wifi")


class PairTest(unittest.TestCase):
    def test_restricted_combinations(self):
        for a, b in (("ble", "ble"), ("usb", "wifi"), ("ble_dongle", "ble_dongle"),
                     ("esp_now", "esp_now"), ("usb", "ble")):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                with open_pair(DeviceInfo("A", STA[0].hex(), "left", transport=a),
                               DeviceInfo("B", STA[1].hex(), "right", transport=b)):
                    self.fail("Unsupported pair")
        with self.assertRaises(ValueError):
            with open_pair(device(0), device(0)):
                self.fail("Duplicated address")

    def start_peers(self, *, hands=(3, 4), collision=False, drop_left=False):
        stack = ExitStack()
        self.addCleanup(stack.close)
        peers = []
        for index in range(2):
            sock = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
            sock.bind((f"127.0.0.{index+1}", peers[0].getsockname()[1] if index else 0))
            peers.append(sock)
        self.clients = {}
        self.received = [[], []]
        def bind(port):
            self.assertNotIn(port, self.clients)
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("127.0.0.1", 0))
            self.clients[port] = sock
            return sock
        stack.enter_context(patch.object(_wifi, "_bind", bind))
        stack.enter_context(patch.object(_wifi, "CONTROL", peers[0].getsockname()[1]))
        stop = Event()
        def send(i, body, port):
            peers[0 if collision else i].sendto(body, self.clients[port].getsockname())
        def run():
            k = 0
            active = set()
            next_tick = monotonic()
            while not stop.is_set():
                for sock in select(peers, [], [], .003)[0]:
                    i = peers.index(sock)
                    data, addr = sock.recvfrom(128)
                    self.received[i].append(data)
                    if data.startswith(b"XJHC") and data[8:] == STA[i]:
                        active.add(i)
                        body = struct.pack("<BBH", 2, hands[i], {3: 28, 4: 137}[hands[i]])
                        sock.sendto(data[:8]+body+STA[i], addr)
                    if data[:3] == b"\xdd\1A":
                        seq, t0, t1 = struct.unpack_from("<Hqq", data, 3)
                        send(i, struct.pack("<BBBH4q", 221, 1, 66, seq, t0+100, t1-t0,
                                            100, t1+100), 3340)
                if 3399 not in self.clients or monotonic() < next_tick:
                    continue
                next_tick = monotonic()+.01
                k += 1
                for i in (1, 0):
                    if k % 5 == 1:
                        send(i, b"EMG_DEVICE_V2|" + STA[i].hex().upper().encode(), 3399)
                    if len(active) < 2 or (drop_left and i == 0 and k > 18):
                        continue
                    # Same sequence numbers, different device clocks and channel values.
                    t = (i+1)*1000000 + k*10000
                    if k % 5 == 1:
                        send(i, struct.pack("<BBBHq", 221, 1, 64, k, t), 3340)
                    sample = bytearray(raw(k, t))
                    sample[12:15] = (i+1).to_bytes(3, "big")
                    send(i, sample, 3333)
                    motion = bytearray(IMU)
                    struct.pack_into("<HI", motion, 3, k, t)
                    for j in range(10):
                        struct.pack_into("<h", motion, 14+20*j, 10+i)
                        struct.pack_into("<II", motion, 294+9*j, t+1000*j, t+1000*j)
                    send(i, motion, 3334)
        def guarded():
            try:
                run()
            except OSError:
                if all(sock.fileno() != -1 for sock in self.clients.values()):
                    raise
        thread = Thread(target=guarded, daemon=True)
        thread.start()
        stack.callback(thread.join, 2)
        stack.callback(stop.set)

    def test_verified_recording(self):
        self.start_peers()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"session"
            result = record_pair(device(1), device(0), root, seconds=.45)
            self.assertEqual(json.loads((root/"session.json").read_text()), result)
            self.assertEqual(result["transport"], "wifi")
            self.assertTrue(result["complete"], result)
            self.assertTrue(result["synchronized"])
            self.assertGreater(result["overlap_us"], 0)
            for i, side in enumerate(("left", "right")):
                self.assertEqual(result[side]["device_id"], STA[i].hex())
                self.assertGreater(result[side]["sync_results"], 0)
                self.assertGreater(self.received[i].count(b"EMG_HOST_V1"), 1)
                for name, column, expected in (("emg", "ch1", i+1), ("imu", "ax", i+10)):
                    with (root/side/(name+".csv")).open() as f:
                        rows = list(csv.DictReader(f))
                    self.assertEqual({int(r[column]) for r in rows}, {expected})
                    self.assertTrue(any(r["host_time_us"] for r in rows))
        self.assertTrue(all(sock.fileno() == -1 for sock in self.clients.values()))

    def test_lost_peer_preserves_other_side(self):
        self.start_peers(drop_left=True)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertWarnsRegex(RuntimeWarning, "no samples"):
                result = record_pair(device(0), device(1), Path(folder)/"pair", seconds=3.55)
            self.assertFalse(result["complete"])
            self.assertIn("3 seconds", result["left"]["error"])
            self.assertTrue(result["right"]["complete"], result["right"])
            self.assertGreater(result["right"]["emg"]["samples"], 100)

    def test_conflicting_hands(self):
        self.start_peers(hands=(3, 3))
        with self.assertRaises(ConnectionError):
            with open_pair(device(0), device(1)):
                self.fail("Same hand twice")

    def test_shared_ip_refused(self):
        self.start_peers(collision=True)
        with self.assertRaisesRegex(ConnectionError, "IP"):
            with open_pair(device(0), device(1)):
                self.fail("Ambiguous IP")
