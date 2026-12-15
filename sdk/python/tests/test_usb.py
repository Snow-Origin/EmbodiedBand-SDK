import csv
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from embodiedband import Band, Recorder, ports
from embodiedband.usb import Decoder

SAMPLE = Path(__file__).resolve().parents[3] / "samples/session-01.hex"
DEVICE = bytes.fromhex("020000000001")


def frame(stream, body, device=DEVICE):
    return struct.pack("<4sBB6sHIQH", b"NBU1", 1, stream, device, 0, 0, 0, len(body)) + body


def raw(seq, t=1000):
    return (struct.pack("<BBHIB", 170, 2, seq, t, 2) + b"\xc0\0\0"
            + b"\x80\0\0" + bytes(21) + b"\xc0\0\2" + bytes(21) + b"\x7f\xff\xff\x55")


def compressed():
    # Rice k=0, order 0, all residuals zero. 256 one-bit codes.
    block = struct.pack("<BBHIH15H", 17, 16, 5, 10, 0, *range(500, 8000, 500))
    block += bytes(16) + bytes([255]) * 32
    return b"R6F2" + block + struct.pack("<I", zlib.crc32(block))


class DecodeTests(unittest.TestCase):
    def test_time_compression_and_header_variants(self):
        for version in (9, 10, 11):
            header = struct.pack("<BBBHIB4x", 187, version, 32, 65535, 1000, 10)
            if version % 2:
                header += bytes(6)
            values = bytes([10]) + bytes(14) + bytes([255]) * 20
            if version == 9:
                body = values + b"".join(struct.pack("<IIB", 1000+i, 900, 3) for i in range(10))
            else:
                # Delta-coded IMU and magnetic timestamps, shared timing flags.
                body = struct.pack("<H", len(values)) + values + bytes([0x15])
                body += struct.pack("<I", 1000) + bytes([1])*9 + struct.pack("<I", 900) + bytes(9) + bytes([3])
            data = header + struct.pack("<H", len(body)) + body + bytes([85])
            packet = data + struct.pack("<I", zlib.crc32(data))
            block, = Decoder().feed(frame(2, packet))
            self.assertEqual(block.device_time_us, tuple(range(1000, 1010)))
            self.assertEqual(block.mag_time_us, (900,) * 10)
            self.assertEqual(block.time_flags, (3,) * 10)

    def test_intra_packet_gap(self):
        blocks = list(Decoder().feed(frame(1, raw(2) + raw(4))))
        self.assertEqual([b.gap_before for b in blocks], [False, True])

    def test_split_and_aggregate(self):
        data = frame(1, raw(65535) + raw(0)) + frame(1, raw(1))
        for cut in range(len(data) + 1):
            d = Decoder()
            blocks = list(d.feed(data[:cut])) + list(d.feed(data[cut:]))
            self.assertEqual([b.seq for b in blocks], [65535, 1])
            self.assertFalse(any(b.gap_before for b in blocks))
            self.assertEqual(blocks[0].values[1][::15], (-8388608, 8388607))

    def test_crc_noise_gap_and_recovery(self):
        corrupt = compressed()[:-1] + bytes([compressed()[-1] ^ 1])
        d = Decoder()
        bad_size = frame(1, b"")[:-2] + b"\xff\xff"
        blocks = list(d.feed(b"noise" + bad_size + frame(1, corrupt) +
                             frame(1, compressed()) + frame(1, raw(22))))
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0].values, ((0,) * 16,) * 16)
        self.assertTrue(blocks[1].gap_before)
        self.assertGreaterEqual(d.rejected, 2)

    def test_imu_grouped_and_crc(self):
        header = struct.pack("<BBBHI B4x", 187, 8, 32, 77, 1000, 10)
        body = bytes([10]) + bytes(14) + bytes([255]) * 20
        body += b"".join(struct.pack("<IIB", 1000 + i, 900, 3) for i in range(10))
        packet = header + struct.pack("<H", len(body)) + body + b"\x55"
        data = packet + struct.pack("<I", zlib.crc32(packet))
        d = Decoder()
        blocks = list(d.feed(frame(2, packet + bytes(4)) + frame(2, data)))
        self.assertEqual(d.rejected, 1)
        self.assertEqual(blocks[0].values, ((0,) * 9,) * 10)
        self.assertEqual(blocks[0].device_time_us[-1], 1009)
        self.assertEqual(blocks[0].mag_time_us[0], 900)

    def test_replay_and_record(self):
        with tempfile.TemporaryDirectory() as tmp, Band.replay(SAMPLE) as band:
            with Recorder(tmp) as rec:
                blocks = list(band.stream())
                for b in blocks:
                    rec.write(b)
            self.assertEqual([b.kind for b in blocks], ["emg", "imu"])
            self.assertEqual(blocks[0].values[0], tuple(range(-8, 8)))
            self.assertEqual(blocks[1].values[0], tuple(range(1, 10)))
            self.assertEqual(band.rejected, 0)
            for name, count in [("emg", 16), ("imu", 10)]:
                with (Path(tmp) / (name + ".csv")).open() as f:
                    rows = list(csv.DictReader(f))
                    self.assertEqual(len(rows), count)
                    self.assertEqual(rows[0]["device_time_us"], "100000")
            with self.assertRaises(FileExistsError):
                with Recorder(tmp):
                    pass

    def test_reject_truncated_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.hex"
            path.write_text("4e42553101")
            with self.assertRaises(ValueError):
                with Band.replay(path) as band:
                    list(band.stream())


class SerialTests(unittest.TestCase):
    @patch("serial.Serial")
    def test_probe_claim_filter_and_release(self, serial):
        port = serial.return_value
        port.in_waiting = 500
        port.read.side_effect = [
            frame(4, b"\1\1" + bytes(62)) + frame(1, raw(5), b"other!") + frame(1, raw(20))
        ]
        with Band.connect(port="COM5") as band:
            self.assertEqual(band.device_id, DEVICE.hex())
            self.assertEqual(next(band.stream()).seq, 20)
        writes = [c.args[0] for c in port.write.call_args_list]
        self.assertEqual(writes[0], b"NBC1\1\4" + bytes(8))
        self.assertEqual(writes[1:], [b"NBC1\1\7" + DEVICE + b"\2\0\1" + bytes([v]) for v in (1, 2)])
        port.close.assert_called_once()

    @patch("serial.Serial")
    def test_wrong_device_closed_before_claim(self, serial):
        port = serial.return_value
        port.in_waiting = 100
        port.read.return_value = frame(4, b"\1\1" + bytes(62))
        with self.assertRaises(ConnectionError):
            with Band.connect(port="COM5", expected_id="020000000002"):
                pass
        port.close.assert_called_once()
        self.assertEqual(port.write.call_count, 1)

    @patch("serial.Serial")
    def test_listing_does_not_open_ports(self, serial):
        self.assertIsInstance(ports(), list)
        serial.assert_not_called()
