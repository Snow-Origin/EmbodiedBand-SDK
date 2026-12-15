"""Display math and offline preview state, without a window or serial port."""
import sys
import unittest
from pathlib import Path

from embodiedband import Block

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/viewer"))
from viewer import Preview, demo_blocks, offsets_ms


class PreviewTests(unittest.TestCase):
    def test_relative_time_and_wrap(self):
        self.assertEqual(offsets_ms((4294966296, 0, 1250)), (-2.25, -1.25, 0))
        self.assertEqual(offsets_ms(()), ())

    def test_demo_has_independent_time_axes(self):
        preview = Preview()
        for block in demo_blocks():
            preview.add(block)
        snap = preview.snapshot()
        self.assertEqual(snap.counts, {"emg": 1024, "imu": 410})
        self.assertEqual(snap.times["emg"][0], -511.5)
        self.assertEqual(snap.times["imu"][0], -511.25)
        self.assertEqual(len(snap.rows["emg"][0]), 16)
        self.assertEqual(len(snap.rows["imu"][0]), 9)

    def test_frozen_data_and_gap_reset(self):
        preview = Preview()
        preview.add(Block("emg", 1, (1000,), ((1,) * 16,)))
        frozen = preview.snapshot()
        preview.add(Block("emg", 5, (2400, 3000), ((2,) * 16, (3,) * 16), gap_before=True))
        current = preview.snapshot(rejected=2)
        self.assertEqual(frozen.rows["emg"][0][0], 1)
        self.assertEqual(frozen.counts["emg"], 1)
        self.assertEqual(current.times["emg"], (-0.6, 0))
        self.assertEqual(current.counts["emg"], 3)
        self.assertEqual((current.gaps, current.rejected), (1, 2))
