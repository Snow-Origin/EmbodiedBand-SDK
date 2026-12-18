"""Optional Orbbec Ego C API (v2.10.6). No device or DLL is opened at import."""
from contextlib import ExitStack, contextmanager
import csv
import ctypes as ct
from fractions import Fraction
import hashlib
import os
from pathlib import Path
from time import monotonic
import warnings

from .replay import new_output

# ob_stream_type and ob_frame_type are different enums in ObTypes.h.
STREAMS = {"color": (2, 2), "left": (11, 13), "right": (12, 14), "top": (16, 18)}
H264 = 6
FRAME_NUMBER = 2
VERSION = "2.10.6"
REFERENCE = "202611211506_2cabec04"
BUILDS = {
    "fb8f9e05dd81353870595151a52bd700ba8c555f2158c5899a7c2c12c6eb2cc1": REFERENCE,
    "eb78cc485c85a5a2d8c330745fb5aea4487157f84ffe5d47c61aeb5dac23e6ba": "202611162234_42c35cfb",
}
P, U, I, S = ct.c_void_p, ct.c_uint32, ct.c_int, ct.c_char_p
# Return type followed by arguments, excluding the trailing ob_error **.
_SIGNATURES = {
    "create_context": (P,),
    "query_device_list": (P, P),
    "device_list_get_count": (U, P),
    "device_list_get_device_uid": (S, P, U),
    "device_list_get_device_name": (S, P, U),
    "device_list_get_device_by_uid": (P, P, S),
    "create_pipeline_with_device": (P, P),
    "create_config": (P,),
    "config_enable_video_stream": (None, P, I, U, U, U, I),
    "pipeline_start_with_config": (None, P, P),
    "pipeline_stop": (None, P),
    "pipeline_wait_for_frameset": (P, P, U),
    "frameset_get_frame": (P, P, I),
    "frame_get_format": (I, P),
    "frame_get_stream_profile": (P, P),
    "video_stream_profile_get_fps": (U, P),
    "frame_get_data_size": (U, P),
    "frame_get_data": (P, P),
    "frame_get_index": (ct.c_uint64, P),
    "frame_get_timestamp_us": (ct.c_uint64, P),
    "frame_get_system_timestamp_us": (ct.c_uint64, P),
    "frame_has_metadata": (ct.c_bool, P, I),
    "frame_get_metadata_value": (ct.c_int64, P, I),
    **{"delete_" + kind: (None, P) for kind in
       ("context", "device_list", "device", "config", "pipeline", "frame", "stream_profile")},
}


class _Api:
    def __init__(self, dll):
        self.dll = dll
        self.version = ".".join(str(getattr(dll, f"ob_get_{part}_version")())
                                for part in ("major", "minor", "patch"))
        if self.version != VERSION:
            raise RuntimeError(f"Expected Orbbec Ego SDK {VERSION}, found {self.version}")
        dll.ob_error_get_message.argtypes = [P]
        dll.ob_error_get_message.restype = S
        dll.ob_delete_error.argtypes = [P]
        dll.ob_delete_error.restype = None
        for name, (result, *args) in _SIGNATURES.items():
            fn = getattr(dll, "ob_" + name)
            fn.argtypes = [*args, ct.POINTER(P)]
            fn.restype = result

    def __call__(self, name, *args):
        error = P()
        result = getattr(self.dll, "ob_" + name)(*args, ct.byref(error))
        if error:
            try:
                msg = self.dll.ob_error_get_message(error) or b"Unknown error"
                raise OSError(f"Orbbec {name}: {msg.decode(errors='replace')}")
            finally:
                self.dll.ob_delete_error(error)
        if result is None and _SIGNATURES[name][0] is not None and name not in (
                "pipeline_wait_for_frameset", "frameset_get_frame"):
            raise OSError(f"Orbbec {name} returned NULL")
        return result


@contextmanager
def _runtime(root):
    root = root or os.environ.get("ORBBEC_SDK_ROOT")
    if not root:
        raise ValueError("Provide --orbbec-sdk or ORBBEC_SDK_ROOT pointing to the extracted SDK")
    path = Path(root).expanduser().resolve()
    if path.is_dir():
        path /= "bin/OrbbecSDK.dll" if os.name == "nt" else "lib/libOrbbecSDK.so"
    if not path.is_file():
        raise FileNotFoundError(f"Cannot find Orbbec SDK library at {path}")
    with ExitStack() as stack:
        if os.name == "nt":
            stack.enter_context(os.add_dll_directory(str(path.parent)))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        api = _Api(ct.CDLL(str(path)))
        api.sha256 = digest
        api.build = BUILDS.get(digest, "unknown")
        if api.build != REFERENCE:
            warnings.warn(f"Orbbec build {api.build} differs from Windows x64 reference {REFERENCE} "
                          f"(SHA-256 {digest})", RuntimeWarning)
        yield api


def _own(stack, api, kind, handle):
    if handle:
        stack.callback(api, "delete_" + kind, handle)
    return handle


@contextmanager
def _devices(root):
    with _runtime(root) as api, ExitStack() as stack:
        context = _own(stack, api, "context", api("create_context"))
        devices = _own(stack, api, "device_list", api("query_device_list", context))
        yield api, devices


def list_devices(root=None):
    """Return local names and UIDs without starting a stream."""
    with _devices(root) as (api, devices):
        return [{"name": api("device_list_get_device_name", devices, i).decode(errors="replace"),
                 "uid": api("device_list_get_device_uid", devices, i).decode()}
                for i in range(api("device_list_get_count", devices))]


def _check_start(av, payload):
    """Require a self-contained, immediately decodable H.264 keyframe."""
    decoder = av.CodecContext.create("h264", "r")
    decoder.thread_count = 1
    decoder.options = {"err_detect": "explode"}
    try:
        frames = decoder.decode(av.Packet(payload))
    except av.error.FFmpegError as exc:
        raise ValueError("Invalid H.264 keyframe at startup") from exc
    if len(frames) != 1 or not frames[0].key_frame or frames[0].is_corrupt or decoder.has_b_frames:
        raise ValueError("Expected one H.264 keyframe without reordering")


def capture(stem, clock, stop, ready, root, uid, stream, info):
    """Copy one H.264 access unit per SDK frame and retain original clock domains."""
    try:
        import av  # Check before opening devices.
    except ImportError as exc:
        raise ImportError("Install the native camera dependencies from ego/requirements-orbbec.txt") from exc

    stream_type, frame_type = STREAMS[stream]
    with _devices(root) as (api, devices), ExitStack() as stack:
        info.update(orbbec_version=api.version, orbbec_build=api.build,
                    orbbec_sha256=api.sha256, stream=stream)
        device = _own(stack, api, "device", api("device_list_get_device_by_uid", devices, uid.encode()))
        pipe = _own(stack, api, "pipeline", api("create_pipeline_with_device", device))
        config = _own(stack, api, "config", api("create_config"))
        api("config_enable_video_stream", config, stream_type, 0, 0, 0, H264)
        api("pipeline_start_with_config", pipe, config)
        stack.callback(api, "pipeline_stop", pipe)
        raw = stack.enter_context(stem.with_suffix(".h264").open("xb"))
        table = stack.enter_context(stem.with_name(stem.name + "_pts.csv").open("x", newline=""))
        pts = csv.writer(table)
        pts.writerow(("timestamp_us", "device_us", "sdk_system_us", "frame_index",
                      "sensor_frame_number", "payload_bytes", "fps"))
        frames = gaps = 0
        last = previous_sensor = None
        deadline = monotonic() + 5
        while not stop.is_set():
            if monotonic() > deadline:
                raise TimeoutError(f"No Orbbec {stream} frame for 5 seconds")
            with ExitStack() as refs:
                group = _own(refs, api, "frame", api("pipeline_wait_for_frameset", pipe, 200))
                received = clock.host_now_us()
                if not group:
                    continue
                frame = _own(refs, api, "frame", api("frameset_get_frame", group, frame_type))
                if not frame:
                    continue
                deadline = monotonic() + 5
                if api("frame_get_format", frame) != H264:
                    raise ValueError("Expected Orbbec H.264 frames")
                if not frames:
                    profile = _own(refs, api, "stream_profile", api("frame_get_stream_profile", frame))
                    fps = api("video_stream_profile_get_fps", profile)
                    if not 0 < fps <= 1000:
                        raise ValueError("Invalid Orbbec profile FPS")
                index = api("frame_get_index", frame)
                sensor = (api("frame_get_metadata_value", frame, FRAME_NUMBER)
                          if api("frame_has_metadata", frame, FRAME_NUMBER) else None)
                if last is not None and (index != last + 1 or (
                        previous_sensor is not None and sensor is not None and sensor != previous_sensor + 1)):
                    gaps += 1
                size = api("frame_get_data_size", frame)
                if not size:
                    raise ValueError("Empty H.264 payload")
                payload = ct.string_at(api("frame_get_data", frame), size)
                if not frames:
                    info["playback_fps"] = fps
                    _check_start(av, payload)
                raw.write(payload)
                pts.writerow((received, api("frame_get_timestamp_us", frame),
                              api("frame_get_system_timestamp_us", frame), index, sensor, size, fps))
                last, previous_sensor = index, sensor
                frames += 1
                if frames == 1 or frames % fps == 0:
                    raw.flush()
                    table.flush()
                info.update(frames=frames, frame_discontinuities=gaps)
                if frames == 1:
                    ready.set()
        if not frames:
            raise OSError("No Orbbec frames received")


def mux(stem, fps):
    """Remux Annex B without recompression. Reject ambiguous packet-to-PTS mappings."""
    import av

    raw = stem.with_suffix(".h264")
    with av.open(str(raw), format="h264") as source, \
            new_output(stem.with_suffix(".mp4"), "xb") as output, \
            av.open(output, "w", format="mp4") as dest, \
            stem.with_name(stem.name + "_pts.csv").open() as table:
        video = source.streams.video[0]
        if video.codec_context.has_b_frames:
            raise ValueError("Reordered H.264 frames are unsupported")
        track = dest.add_stream_from_template(video)
        packets = (packet for packet in source.demux(video) if packet.size)
        for i, (packet, row) in enumerate(zip(packets, csv.DictReader(table), strict=True)):
            if packet.size != int(row["payload_bytes"]) or (not i and not packet.is_keyframe):
                raise ValueError("Expected one H.264 picture per SDK frame starting at a keyframe")
            packet.stream = track
            packet.time_base = Fraction(1, fps)
            packet.pts = packet.dts = i
            packet.duration = 1
            dest.mux(packet)
