"""Serve the USB motion demo on loopback. No device is opened until the user starts."""
import argparse
from base64 import b64encode
from collections import deque
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from math import hypot
from pathlib import Path
import secrets
from threading import Lock
import webbrowser

from embodiedband import Band, ports


DEMO = Path(__file__).resolve().parents[1] / "motion"
# Public Snow Origin S01 excerpt only. Never embed a local camera recording.
FILM_SHA256 = "6837bc805bb72cbfaa663c951d9b0d5d1ac3f171b866345ea7bfec9f9d76de97"


def live_page(lang):
    """Build the USB interface in memory for the loopback server."""
    page = (DEMO / "live.tmpl").read_text(encoding="utf-8")
    logo = (DEMO.parents[1] / "docs/assets/snow-origin.png").read_bytes()
    film = (DEMO / "emgforce-s01.webm").read_bytes()
    if sha256(film).hexdigest() != FILM_SHA256:
        raise ValueError("Unexpected EmgForce film. Restore the public S01 demo asset.")
    scripts = ("synthetic.js", "hand.js", "force.js", "samples.js", "signals.js", "live.js", "player.js")
    code = "\n".join((DEMO / name).read_text(encoding="utf-8") for name in scripts)
    return (page.replace("{{LANG}}", "en" if lang == "en" else "zh-CN")
            .replace("{{STYLE}}", (DEMO / "style.css").read_text(encoding="utf-8"))
            .replace("{{LOGO}}", b64encode(logo).decode())
            .replace("{{SCRIPT}}", code)
            .replace("{{FILM}}", b64encode(film).decode()))


def windows(band, repeat=False):
    """Emit complete 100 ms device-time windows shared by EMG and IMU."""
    pending = {"emg": deque(), "imu": deque()}
    latest, first, counts = {}, {}, {"emg": 0, "imu": 0}
    origin = anchor = None
    index = gaps = 0
    for block in band.stream():
        kind = block.kind
        gaps += int(block.gap_before)
        for timestamp, row in zip(block.device_time_us, block.values):
            if anchor is None:
                anchor = timestamp
            # Map each tick to the nearest epoch, including interleaved blocks at rollover.
            delta = ((timestamp - anchor + 2**31) % 2**32) - 2**31
            tick = anchor + delta
            anchor = max(anchor, tick)
            if kind in latest and tick <= latest[kind]:
                raise ValueError("Device clock discontinuity")
            first.setdefault(kind, tick)
            latest[kind] = tick
            counts[kind] += 1
            value = row if kind == "emg" else hypot(*row[3:6])
            pending[kind].append((tick, value))
        if max(latest.values()) - (min(latest.values()) if len(latest)==2 else min(first.values())) > 1_000_000:
            raise TimeoutError("Missing sensor stream")
        if len(latest) < 2:
            continue
        if origin is None:
            origin = max(first.values())
        while min(latest.values()) >= origin + 100_000:
            frame = {"index": index, "gaps": gaps, "rejected": band.rejected}
            for name, queue in pending.items():
                rows = []
                while queue and queue[0][0] < origin + 100_000:
                    t, value = queue.popleft()
                    if t >= origin:
                        rows.append((t-origin, value))
                if not rows:
                    raise TimeoutError("Empty sensor window")
                frame[name] = rows
                frame[name+"Hz"] = round((counts[name]-1)*1e6/(latest[name]-first[name]), 1)
            yield frame
            origin += 100_000
            index = (index+1) % 100
            if not index and not repeat:
                return
    raise TimeoutError("Stream ended early")


class MotionServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, page, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.page = page.encode("utf-8")
        self.busy = Lock()
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.prefix = "/" + secrets.token_urlsafe(24) + "/"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self, action):
        return (self.headers.get("Host") == self.server.origin[7:]
                and self.path == self.server.prefix + action)

    def begin(self, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

    def send(self, data):
        self.wfile.write((json.dumps(data, separators=(",", ":"))+"\n").encode())

    def do_GET(self):
        if self.allowed(""):
            self.begin("text/html; charset=utf-8")
            self.wfile.write(self.server.page)
        elif self.allowed("ports"):
            self.begin("application/json")
            self.send(ports())
        else:
            self.send_error(404)

    def do_POST(self):
        if not (self.allowed("stream") and self.headers.get("Origin") == self.server.origin
                and self.headers.get("Content-Type") == "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 512:
                raise ValueError
            req = json.loads(self.rfile.read(size))
            port = req["port"]
            if port not in ports():
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        if not self.server.busy.acquire(blocking=False):
            return self.send_error(409)
        try:
            self.connection.settimeout(2)
            self.begin("application/x-ndjson")
            try:
                with Band.connect(port=port) as band:
                    for frame in windows(band, req.get("repeat") is True):
                        self.send(frame)
                self.send({"done": True})
            except (OSError, ValueError, RuntimeError):
                self.send({"error": "stream"})
        except OSError:
            pass  # Browser closed or canceled. The context manager releases the band.
        finally:
            self.server.busy.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with MotionServer(live_page(args.lang)) as server:
        url = server.origin + server.prefix
        print("Open locally to select the USB port. Ctrl+C stops the server.", url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
