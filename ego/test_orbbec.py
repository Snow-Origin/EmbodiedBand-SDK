"""Exercise the native capture boundary with synthetic H.264, without a DLL or devices."""
from contextlib import nullcontext
import csv
import ctypes as ct
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import sleep
import unittest
from unittest.mock import MagicMock, patch

import av
import numpy as np

from embodiedband import Band
from ego import orbbec, record


def pictures():
    codec = av.CodecContext.create("libx264", "w")
    codec.width, codec.height = 96, 64
    codec.pix_fmt = "yuv420p"
    codec.time_base = Fraction(1, 30)
    codec.options = {"tune": "zerolatency"}
    for i in range(12):
        frame = av.VideoFrame.from_ndarray(np.full((64, 96, 3), i * 20, np.uint8), format="rgb24")
        frame.pts = i
        for packet in codec.encode(frame):
            yield bytes(packet)
    for packet in codec.encode(None):
        yield bytes(packet)


class FakeCamera:
    version = orbbec.VERSION

    def __init__(self):
        self.packets = list(pictures())
        self.calls = []
        self.index = -1
        self.third = Event()

    def __call__(self, name, *args):
        self.calls.append((name, *args))
        if name == "pipeline_wait_for_frameset":
            sleep(.01)
            if self.index + 1 == len(self.packets):
                return None
            self.index += 1
            self.payload = ct.create_string_buffer(self.packets[self.index])
            if self.index == 2:
                self.third.set()
            return "set"
        return {
            "device_list_get_count": 1, "device_list_get_device_uid": b"TEST-UID",
            "device_list_get_device_name": b"Camera", "frame_get_format": 6,
            "video_stream_profile_get_fps": 30, "frame_get_index": self.index,
            "frame_has_metadata": True, "frame_get_metadata_value": self.index + 20,
            "frame_get_data_size": len(self.packets[self.index]),
            "frame_get_data": getattr(self, "payload", None),
            "frame_get_timestamp_us": 10000 + self.index * 33333,
            "frame_get_system_timestamp_us": 50000 + self.index * 33333,
        }.get(name, name)


class NativeTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "session"
        self.options = dict(backend="orbbec", port="mock", uid="TEST-UID", stream="left", side="right")

    def test_selection(self):
        for opts in ({"uid": None}, {"camera": 0}, {"backend": "uvc"}, {"stream": "bad"},
                     {"demo": True}, {"backend": "other"}):
            with self.assertRaises(ValueError):
                record(self.out, **(self.options | opts))
        self.assertFalse(self.out.exists())
        with patch("ego.cv2.VideoCapture") as uvc, patch("ego.Band.connect") as connect:
            with self.assertRaises(FileNotFoundError):
                record(self.out, orbbec_sdk=self.out.parent / "missing", **self.options)
            uvc.assert_not_called()
            connect.assert_not_called()

    def test_sdk_error_freed(self):
        dll = MagicMock()
        for part, number in zip(("major", "minor", "patch"), (2, 10, 6)):
            getattr(dll, f"ob_get_{part}_version").return_value = number
        api = orbbec._Api(dll)
        def fail(error):
            ct.cast(error, ct.POINTER(ct.c_void_p))[0] = 123
        dll.ob_create_context.side_effect = fail
        dll.ob_error_get_message.return_value = b"test error"
        with self.assertRaisesRegex(OSError, "test error"):
            api("create_context")
        dll.ob_delete_error.assert_called_once()
        dll.ob_get_patch_version.return_value = 5
        with self.assertRaises(RuntimeError):
            orbbec._Api(dll)

    def test_listing_and_cleanup(self):
        camera = FakeCamera()
        with patch("ego.orbbec._runtime", return_value=nullcontext(camera)):
            self.assertEqual(orbbec.list_devices(), [{"name": "Camera", "uid": "TEST-UID"}])
            self.assertNotIn(("create_config",), camera.calls)
            with patch("ego.orbbec.monotonic", side_effect=[0, 10]), \
                    patch("ego.Band.connect") as connect, self.assertRaises(TimeoutError):
                record(self.out, **self.options)
            connect.assert_not_called()
        self.assertEqual([x[0] for x in camera.calls[-6:]], [
            "pipeline_stop", "delete_config", "delete_pipeline", "delete_device",
            "delete_device_list", "delete_context"])
        self.assertFalse(json.loads((self.out / "quality.json").read_text())["complete"])

    def test_record(self):
        for gap in (False, True):
            with self.subTest(gap=gap):
                camera = FakeCamera()
                sample = Path(__file__).resolve().parents[1] / "samples/session-01.hex"
                with Band.replay(sample) as src:
                    blocks = list(src.stream())

                def stream(*, sync, seconds, stop):
                    start = band.clock.host_now_us()
                    for block in blocks:
                        times = tuple(start + i * 10000 for i in range(len(block.values)))
                        yield replace(block, host_time_us=times)
                    self.assertTrue(camera.third.wait(2))

                def call(name, *args):
                    result = camera(name, *args)
                    if gap and name == "frame_get_index" and result >= 2:
                        return result + 1
                    return result

                call.version = camera.version
                out = self.out / str(gap)
                with patch("ego.orbbec._runtime", return_value=nullcontext(call)), \
                        patch("ego.Band.connect") as connect:
                    band = connect.return_value.__enter__.return_value
                    band.stream.side_effect = stream
                    band.health.return_value = dict(complete=True, emg=dict(samples=16), imu=dict(samples=10))
                    report = record(out, **self.options)
                self.assertEqual(report["source"], "usb+orbbec")
                self.assertEqual(report["view"], "left")
                self.assertGreater(report["matched_frames"], 0)
                self.assertEqual(report["complete"], not gap)
                self.assertEqual(report["frame_discontinuities"], int(gap))
                self.assertNotIn("TEST-UID", (out / "quality.json").read_text())
                self.assertIn(("device_list_get_device_by_uid", "query_device_list", b"TEST-UID"), camera.calls)
                self.assertIn(("config_enable_video_stream", "create_config", 11, 0, 0, 0, 6), camera.calls)
                self.assertIn(("frameset_get_frame", "set", 13), camera.calls)
                self.assertEqual(camera.calls.count(("delete_frame", "set")), report["frames"])
                self.assertEqual(camera.calls.count(("delete_frame", "frameset_get_frame")), report["frames"])
                with next(out.rglob("*_pts.csv")).open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), report["frames"])
                self.assertFalse(list(out.rglob("*.h264")))
                self.assertEqual(rows[0]["device_us"], "10000")
                self.assertEqual(rows[0]["sdk_system_us"], "50000")
                self.assertEqual(rows[0]["sensor_frame_number"], "20")
                with av.open(str(next(out.rglob("*.mp4")))) as video:
                    self.assertEqual(video.streams.video[0].name, "h264")
                    self.assertEqual([frame.time for frame in video.decode(video=0)],
                                     [i / 30 for i in range(len(rows))])

    def test_bad_packet_boundary(self):
        stem = self.out
        raw = stem.with_suffix(".h264")
        raw.write_bytes(b"".join(pictures()))
        stem.with_name("session_pts.csv").write_text("payload_bytes\n1\n")
        with self.assertRaises(ValueError):
            orbbec.mux(stem, 30)
        self.assertTrue(raw.exists())
