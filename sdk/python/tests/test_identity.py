import csv
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from embodiedband import Recorder, discover
from embodiedband.device import Query
from test_capture import Port, motion
from test_usb import DEVICE, frame
from embodiedband.usb import Decoder


def status(sn=b"02264800001", mac=DEVICE):
    return struct.pack("<BBBi17s13s32s", 1, 1, 0xae, 3900, sn, mac.hex().upper().encode(), b"0.3.7")


class FullPort(Port):
    def write(self, packet):
        if packet[5] != 10:
            return super().write(packet)
        self.writes.append(packet)
        request = packet[14:]
        if request == b"\1\1":
            self.data += frame(10, status())
        elif request[:2] == b"\1\x0f":
            self.data += frame(10, request + b"\2\4\x89\0" + DEVICE) + frame(2, motion())
        else:
            raise AssertionError("Unexpected legacy fallback")
        return len(packet)


class IdentityTests(unittest.TestCase):
    def test_legacy_timeout_without_inventing_code(self):
        class Legacy(Port):
            def write(self, packet):
                if packet[14:16] == b"\1\x0f":
                    return len(packet)
                return super().write(packet)
        with patch("embodiedband.serial.Serial", return_value=Legacy()):
            info, = discover(["COM7"])
        self.assertEqual((info.hand, info.hand_id, info.hand_code), ("left", 3, None))

    def test_full_identity_in_one_open(self):
        with patch("embodiedband.serial.Serial", return_value=FullPort()) as serial:
            info, = discover(["COM7"])
        serial.assert_called_once()
        self.assertEqual((info.sn, info.hand, info.hand_id, info.hand_code),
                         ("02264800001", "right", 4, 0x89))
        self.assertTrue(info.hand_code_stored)

    def test_invalid_or_stale(self):
        q = Query("COM7", DEVICE)
        q.accept(status())
        q.accept(b"\1\x0f" + bytes(4) + b"\2\3\x1c\0" + DEVICE)
        self.assertFalse(q.got_hand)
        for body in (b"\2\3\x89\0" + DEVICE, b"\2\3\x1c\0" + bytes(6),
                     b"\2\3\x1c\1" + DEVICE):
            with self.assertRaises(ConnectionError):
                q.accept(q.code_request + body)
        q.accept(q.code_request + b"\2\3\x1c\0" + DEVICE)
        self.assertEqual(q.info.hand, "left")

    def test_serial_validation(self):
        for sn in (b"02265400001", b"02264800000", b"0226480000x", b"01264800001", b""):
            q = Query("COM7", DEVICE)
            q.accept(status(sn))
            self.assertIsNone(q.info.sn)
        q.accept(status(b"0226480001"))
        self.assertEqual(q.info.sn, "0226480001")

    def test_fixed_slot_pose(self):
        packet = bytearray(motion())
        packet[38:40] = bytes((5, 8))
        struct.pack_into("<4h", packet, 220, 32767, -10, 2, 3)
        block, = Decoder().feed(frame(2, packet))
        self.assertEqual(block.q15, ((32767, -10, 2, 3),))
        self.assertEqual((block.heading_unc_deg, block.mag_gain8), ((5,), (8,)))
        with tempfile.TemporaryDirectory() as root:
            with Recorder(root, pose=True, sync=True) as writer:
                writer.write(block)
            with (Path(root) / "imu.csv").open(newline="") as f:
                row, = csv.DictReader(f)
            self.assertEqual([row[k] for k in ("qw", "qx", "qy", "qz", "heading_unc_deg",
                                                "mag_gain8", "host_time_us", "sync_rtt_us")],
                             ["32767", "-10", "2", "3", "5", "8", "", ""])
