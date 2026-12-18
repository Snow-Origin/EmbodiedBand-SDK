"""Check the formats shared by the C and Python receivers against identical bytes."""
from pathlib import Path
import re
import struct
import unittest

from embodiedband._emg import unpack_emg
from embodiedband.usb import Decoder
from test_usb import frame


class SharedVectors(unittest.TestCase):
    def test_c_reference_rows(self):
        header = Path(__file__).resolve().parents[2] / "c/tests/vectors.h"
        vectors = {key: bytes(map(int, data.strip(",").split(",")))
                   for key, data in re.findall(r"char (\w+)\[\] = \{([0-9,]+)\}",
                                               header.read_text(encoding="utf-8"))}
        seen = set()
        for key, wire in vectors.items():
            if not key.startswith("wire"):
                continue
            expected = vectors[key.replace("wire", "expected")]
            if wire.startswith((b"ER", b"\xac\x01")):
                self.assertEqual(b"".join(unpack_emg(wire)), expected, key)
                seen.add(wire[:3] if wire.startswith(b"ER") else b"BP1")
            elif wire.startswith(b"R6F2"):
                seen.add("R6F2")
                block, = Decoder().feed(frame(1, wire))
                self.assertEqual(len(block.values) * 64, len(expected))
                for j, row in enumerate(block.values):
                    raw = expected[j*64:(j+1)*64]
                    self.assertEqual(block.status[j], (raw[9:12]+raw[36:39]).hex())
                    for ch, code in enumerate(row):
                        offset = 12 + ch*3 + (ch//8)*3
                        self.assertEqual(code, int.from_bytes(raw[offset:offset+3], "big", signed=True))
            elif wire[0] == 187:
                seen.add(wire[1])
                block, = Decoder().feed(frame(2, wire))
                n = expected[9]
                h = 14 if expected[1] == 6 else 20
                self.assertEqual(len(block.q15), n)
                for j in range(n):
                    self.assertEqual(block.values[j], struct.unpack_from("<9h", expected, h+20*j))
                    self.assertEqual((block.heading_unc_deg[j], block.mag_gain8[j]),
                                     struct.unpack_from("BB", expected, h+20*j+18))
                    self.assertEqual(block.q15[j], struct.unpack_from("<4h", expected, h+20*n+8*j))
                    self.assertEqual((block.device_time_us[j], block.mag_time_us[j], block.time_flags[j]),
                                     struct.unpack_from("<IIB", expected, h+28*n+9*j))
        self.assertEqual(seen, {b"ER\2", b"ER\3", b"BP1", "R6F2", 8, 9, 10, 11})
