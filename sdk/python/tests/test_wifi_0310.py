"""Ordinary Wi-Fi 0.3.10 mapping and recovery, without a device."""
import struct
import unittest
from unittest.mock import Mock

from embodiedband import Band
from embodiedband.clock import Clock, WifiClock
from embodiedband._wifi_replay import WifiReceiver
from embodiedband.usb import _emg_blocks
from test_usb import DEVICE, raw
from test_wireless import DATA, IMU, SYNC

WIRE = DATA["wifi"]
OFFSET = 1700000000000000


def imu(seq):
    packet = bytearray(IMU)
    struct.pack_into("<H", packet, 3, seq)
    packet[9] = 5  # raw v6 still uses ten slots in each column
    return bytes(packet)


def replay(*seqs):
    return b"IR\1" + b"".join(struct.pack("<H", len(IMU)) + imu(seq) for seq in seqs)


def emg(t):
    return _emg_blocks(raw(1, t & 0xffffffff))[0]


def mapping(seq, ref, *, rtt=5000, offset=OFFSET, kind=67):
    return struct.pack("<BBBH4q", 221, 1, kind, seq, ref, offset, rtt, ref+offset)


class WifiProtocol(unittest.TestCase):
    def test_ptp_and_holdover(self):
        c = WifiClock()
        c.handle(WIRE["ptp_holdover"], 0)
        c.handle(mapping(1, 100000, rtt=40001), 0)
        c.handle(WIRE["ptp"][:-1], 0)
        corrupted = bytearray(WIRE["ptp"])
        corrupted[-1] ^= 1
        c.handle(corrupted, 0)
        self.assertEqual(c.accepted, 0)
        c.handle(WIRE["ptp"], 0)
        self.assertIsNone(c.handle(SYNC, 10))
        c.handle(WIRE["ptp"], 10)
        self.assertEqual(c.accepted, 1)
        self.assertFalse(c.stamp(emg(99999), 20, False).host_time_us)
        for rtt, drift in ((40000, 0), (120001, 0), (50000, 102)):
            c.handle(mapping(0, 1100000, kind=68, rtt=rtt, offset=OFFSET+drift), 1000000)
        self.assertEqual(c.accepted, 1)
        c.handle(WIRE["ptp_holdover"], 1000000)
        self.assertEqual(c.accepted, 2)
        block = c.stamp(emg(1100500), 1001000, False)
        self.assertEqual(block.sync_source, "ptp_holdover")
        self.assertEqual(block.host_time_us, (OFFSET+1100500,))
        self.assertEqual(block.sync_rtt_us, 50000)
        self.assertFalse(c.stamp(emg(1100500), 4000000, False).host_time_us)
        self.assertFalse(c.stamp(emg(4100000), 3999999, True).host_time_us)
        for i in range(2, 7):
            c.handle(mapping(i, 100000+i*1000000, kind=68, rtt=60000), i*1000000)
        self.assertEqual(c.accepted, 6)  # holdover cannot renew the good measurement
        plain = Clock()
        plain.handle(WIRE["ptp"])
        self.assertEqual(plain.accepted, 0)

    def test_shared_correction_and_history(self):
        c = WifiClock()
        ref = 2**32-100
        c.handle(mapping(1, ref), 0)
        c.handle(mapping(2, ref+1000000, offset=OFFSET+500), 1000000)
        block = c.stamp(emg(ref+1004000), 1010000, False)
        self.assertEqual(block.host_time_us, (ref+1004000+OFFSET+2,))
        self.assertEqual(c.stamp(emg(ref+200), 7500000, True).host_time_us, (ref+200+OFFSET,))
        self.assertFalse(c.stamp(emg(ref+200), 8100000, True).host_time_us)
        self.assertFalse(c.stamp(emg(ref+200), 7500000, False).host_time_us)
        c.handle(mapping(3, ref+5100000), 5100000)
        self.assertFalse(c.stamp(emg(ref+5000000), 5200000, True).host_time_us)

    def test_imu_wrap_and_atomic_replay(self):
        sent = []
        rx = WifiReceiver(sent.append)
        self.assertEqual(len(rx.feed(2, imu(65534), 0)[0].values), 5)
        self.assertFalse(rx.feed(2, imu(1), .1))
        self.assertEqual(sent, [WIRE["imu_range"]])
        for bad in (b"IR\1", replay(65535, 1), replay(65535, 0)[:-1],
                    replay(1, 2, 3, 4, 5), replay(65535)+b"\0"):
            self.assertFalse(rx.feed(2, bad, .11))
        self.assertEqual(rx.rejected, 5)
        blocks = rx.feed(2, replay(65535, 0), .12)
        self.assertEqual([b.seq for b in blocks], [65535, 0, 1])
        self.assertFalse(any(b.gap_before for b in blocks))
        self.assertFalse(rx.feed(2, imu(1), .2))
        rx.feed(2, imu(8), .3)
        self.assertTrue(rx.flush(.4, force=True)[0].gap_before)
        rx.feed(2, imu(10), .5)
        self.assertEqual(sent[-1], WIRE["imu_nack"])
        self.assertFalse(rx.flush(8.49))
        self.assertTrue(rx.flush(8.5)[0].gap_before)

    def test_emg_segments_and_overlapping_full_blocks(self):
        sent = []
        rx = WifiReceiver(sent.append)
        rx.feed(1, raw(65534), 0)
        self.assertFalse(rx.feed(1, raw(201), .01))
        self.assertEqual(sent, [bytes.fromhex("EE 01 01 01 00 C8 00 55")])
        rx.flush(.06)
        self.assertEqual(sent[-1], bytes.fromhex("EE 01 01 FF FF 00 00 55"))
        rx.feed(1, raw(1)+raw(2), .07)
        blocks = rx.feed(1, raw(65534)+raw(65535)+raw(0)+raw(1), .08)
        self.assertEqual([b.seq for b in blocks], [65535, 1])
        self.assertEqual(sum(len(b.values) for b in blocks), 4)
        self.assertFalse(any(b.gap_before for b in blocks))
        self.assertTrue(rx.flush(.09, force=True)[0].gap_before)

    def test_partial_recovery_does_not_extend_deadline(self):
        rx = WifiReceiver(lambda _: None)
        rx.feed(1, raw(0), 0)
        rx.feed(1, raw(4), .1)
        self.assertFalse(rx.feed(1, raw(3), 7.8))
        blocks = rx.flush(8.1)
        self.assertEqual([b.seq for b in blocks], [3, 4])
        self.assertEqual([b.gap_before for b in blocks], [True, False])

    def test_historical_mapping_only_for_missing_samples(self):
        c = WifiClock()
        c.handle(WIRE["ptp"], 0)
        rx = WifiReceiver(lambda _: None)
        rx.feed(1, raw(1, 100000), 0, c, 0)
        rx.feed(1, raw(3, 101000), .01, c, 10000)
        blocks = rx.feed(1, raw(2, 100500)+raw(3, 101000)+raw(4, 101500), 5, c, 5000000)
        self.assertEqual([b.seq for b in blocks], [2, 3, 4])
        self.assertEqual([b.sync_source for b in blocks], ["ptp", "ptp", "invalid"])

    def test_wifi_session_commands_and_ingress(self):
        b = Band.connect(transport="wifi", address=DEVICE.hex())
        with self.assertRaises(RuntimeError):
            b.set_wifi_imu_group(5)
        b._active = True
        link = b._radio
        link.router = Mock(error=None, sockets={p: Mock() for p in (0, 3333, 3334, 3340)})
        link.ip = "127.0.0.1"
        b.set_wifi_imu_group(5)
        link.sockets[0].sendto.assert_called_once_with(WIRE["imu_group_5"], (link.ip, 3335))
        with self.assertRaises(ValueError):
            b.set_wifi_imu_group(10)
        for stream, data, arrival in ((3, WIRE["ptp"], 100), (1, raw(1, 100000), 200),
                                      (2, imu(8), 300), (2, imu(10), 400)):
            link.incoming.put((stream, data, (link.ip, 3335), arrival))
        blocks = list(b.stream(sync=True, seconds=.08))
        self.assertEqual([b.sync_source for b in blocks], ["ptp"]*3)
        self.assertTrue(blocks[-1].gap_before)
        link.sockets[3340].sendto.assert_not_called()
        link.sockets[3334].sendto.assert_called_with(WIRE["imu_nack"], (link.ip, 3335))
