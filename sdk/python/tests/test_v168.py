import math
import unittest
from pathlib import Path
from xml.etree import ElementTree

from embodiedband import Band, v168


class DefinitionTests(unittest.TestCase):
    def test_bilingual_map_matches_sdk(self):
        docs = Path(__file__).resolve().parents[3] / "docs"
        page = (docs / "protocol/electrodes.md").read_text(encoding="utf-8")
        english, chinese = page.split("\n## 简体中文\n")
        for guide, folder in ((english, "en"), (chinese, "")):
            picture = ElementTree.parse(docs / "assets" / folder / "electrodes.svg")
            labels = [t.text for t in picture.iter("{http://www.w3.org/2000/svg}text")]
            for ch, s in enumerate(v168.ELECTRODES, 1):
                adc = "A" if ch <= 8 else "B"
                self.assertIn(f"| CH{ch} | {adc}{(ch-1)%8+1} | S{s} | S{s} |", guide)
                self.assertEqual(labels[labels.index(f"S{s}") + 1], f"CH{ch}")

    def test_electrodes(self):
        self.assertEqual(v168.ELECTRODES, (16, 15, 14, 2, 4, 6, 8, 10, 12, 1, 3, 5, 7, 9, 11, 13))
        self.assertEqual(v168.by_electrode(range(1, 17)),
                         (10, 4, 11, 5, 12, 6, 13, 7, 14, 8, 15, 9, 16, 3, 2, 1))
        with self.assertRaises(ValueError):
            v168.by_electrode(range(15))

    def test_nominal_units(self):
        file = Path(__file__).resolve().parents[3] / "samples/session-01.hex"
        emg, imu = Band.replay(file).stream()
        self.assertEqual(v168.emg_uv(-8388608), -200000)
        self.assertAlmostEqual(v168.emg_uv(emg.values[0][0]), -0.19073486328125)
        a, g, m = v168.imu_si(imu.values[0])
        self.assertAlmostEqual(a[1], 2 * .000488 * 9.80665)
        self.assertAlmostEqual(g[2], math.radians(.84))
        self.assertAlmostEqual(m[0], 1.05e-6, places=12)
        with self.assertRaises(ValueError):
            v168.imu_si([1] * 8)
