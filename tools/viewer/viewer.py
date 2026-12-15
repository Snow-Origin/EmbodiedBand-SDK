"""XJ002 USB preview. Recording runs on the reader thread before display decimation."""
import argparse
from collections import deque
from contextlib import ExitStack
from datetime import datetime
from math import exp, sin, tau
from pathlib import Path
from queue import Empty, SimpleQueue
from random import Random
import struct
from threading import Event, Thread
from time import monotonic

from embodiedband import Band, Recorder, ports
from embodiedband.usb import Decoder, UP

SIGNALS = {"emg": [f"CH{i}" for i in range(1, 17)],
           "imu": "AX AY AZ GX GY GZ MX MY MZ".split()}


def demo_blocks():
    """Generate synthetic wire frames for display, separate from the exact test vector."""
    rng = Random(168)
    decoder = Decoder()
    device = bytes.fromhex("020000000001")
    for seq in range(105):
        if seq < 64:
            stream = 1
            data = bytearray()
            for n in range(seq * 16, seq * 16 + 16):
                data.extend(struct.pack("<BBHIB", 170, 2, n, n * 500, 2))
                for ch in range(16):
                    if ch % 8 == 0:
                        data.extend(b"\xc0\x00\x00")
                    t = n / 1024 - 0.024 * sin(ch)
                    envelope = (0.045 + exp(-((t-0.29)/0.085)**2) +
                                (0.65 + 0.35*sin(ch))*exp(-((t-0.68)/0.13)**2))
                    value = round(1800 * envelope * rng.uniform(-1, 1))
                    data.extend(value.to_bytes(3, "big", signed=True))
                data.append(85)
        else:
            stream = 2
            start = (seq - 64) * 10
            data = bytearray(struct.pack("<BBBHIB4x", 187, 6, 32, seq-64, start*1250, 10))
            for n in range(start, start+10):
                row = [round(1000*sin(tau*n/410*(1+j%3) + j)) for j in range(9)]
                data.extend(struct.pack("<9hBB", *row, 0, 0))
            data.extend(bytes(80))
            for n in range(start, start+10):
                data.extend(struct.pack("<IIB", n*1250, n*1250, 3))
            data.append(85)
        yield from decoder.feed(UP.pack(b"NBU1", 1, stream, device, seq, 0, 0, len(data)) + data)
    if decoder.rejected:
        raise ValueError("Invalid synthetic preview")


class Preview:
    def __init__(self):
        self.rows = {key: deque(maxlen=1200) for key in SIGNALS}
        self.counts = dict.fromkeys(SIGNALS, 0)
        self.gaps = 0

    def add(self, block):
        if block.gap_before:
            self.gaps += 1
            self.rows[block.kind].clear()
        self.rows[block.kind].extend(block.values)
        self.counts[block.kind] += len(block.values)

    def summary(self):
        return f"EMG / IMU   {self.counts['emg']} / {self.counts['imu']}    序号不连续   {self.gaps}"


def capture(port, stop, record, messages):
    recorder = None
    preview = Preview()
    last = 0
    try:
        with Band.connect(port=port) as band, ExitStack() as files:
            messages.put(("connected", port))
            for block in band.stream(stop=stop):
                if record.is_set() and recorder is None:
                    path = Path("recordings") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                    recorder = files.enter_context(Recorder(path))
                    messages.put(("note", f"录制中   {path}"))
                if recorder is not None:
                    if record.is_set():
                        recorder.write(block)
                    else:
                        files.close()
                        messages.put(("note", saved(recorder)))
                        recorder = None
                preview.add(block)
                if monotonic() - last >= 0.08:
                    rows = {k: tuple(v) for k, v in preview.rows.items()}
                    messages.put(("plot", (rows, preview.summary() + f"    拒收   {band.rejected}")))
                    last = monotonic()
        messages.put(("done", saved(recorder) if recorder else "已断开"))
    except Exception as error:
        messages.put(("done", f"采集中断，请检查端口及文件   {error}"))


def saved(recorder):
    result = "已保存" if all(recorder.counts.values()) else "数据不完整"
    return f"{result}   {recorder.directory}    {recorder.counts}    序号不连续 {recorder.gaps}"


def draw(canvas, rows):
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    step = height / 25
    track = 0
    for kind, labels in SIGNALS.items():
        samples = rows[kind]
        color = "#58dfcb" if kind == "emg" else "#ffbc6c"
        for i, label in enumerate(labels):
            y = (track + 0.5) * step
            track += 1
            canvas.create_text(16, y, text=label, fill=color, anchor="w")
            canvas.create_line(68, y, width-84, y, fill="#213a4e")
            if len(samples) < 2:
                continue
            values = [row[i] for row in samples]
            lo, hi = min(values), max(values)
            scale = step * 0.8 / max(1, hi-lo)
            points = [(68 + j*(width-152)/(len(values)-1), y - (v-(lo+hi)/2)*scale)
                      for j, v in enumerate(values)]
            canvas.create_line(points, fill=color)
            canvas.create_text(width-14, y, text=str(values[-1]), fill="#eaf3fd", anchor="e")


def main():
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Snow Origin   /   XJ002 USB Viewer")
    root.geometry("1040x800")
    root.minsize(720, 610)
    bar = ttk.Frame(root, padding=12)
    bar.pack(fill="x")
    ttk.Label(bar, text="XJ002   /   USB 有线   ", font=("Segoe UI", 12, "bold")).pack(side="left")
    selector = ttk.Combobox(bar, width=12)
    selector.pack(side="left", padx=5)
    note = tk.StringVar(value="选择腕带端口后连接，或打开离线样例")
    stats = tk.StringVar()
    ttk.Label(root, textvariable=note, padding=(14, 4), wraplength=900).pack(anchor="w")
    ttk.Label(root, textvariable=stats, padding=(14, 4)).pack(anchor="w")
    canvas = tk.Canvas(root, bg="#0e2233", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    ttk.Label(root, padding=8, text="青色 EMG   /   橙色 IMU      各行独立缩放，右侧为最新码值。横轴为样本顺序，两组信号未对时。").pack()
    stop, record, messages = Event(), Event(), SimpleQueue()
    worker = None
    latest = {k: () for k in SIGNALS}

    def refresh():
        selector["values"] = ports()

    def display(rows, summary):
        latest.update(rows)
        stats.set(summary)
        draw(canvas, latest)

    def demo():
        preview = Preview()
        for block in demo_blocks():
            preview.add(block)
        note.set("离线样例   /   合成波形，仅用于演示")
        display(preview.rows, preview.summary())

    def toggle():
        if record.is_set():
            record.clear()
            record_btn.configure(text="开始录制")
        else:
            record.set()
            record_btn.configure(text="停止录制")

    def connect():
        nonlocal worker
        if worker is not None:
            stop.set()
            connect_btn.configure(state="disabled")
            record_btn.configure(state="disabled")
            return
        port = selector.get().strip()
        if port not in ports():
            note.set("请刷新端口并选择直连腕带的串口")
            return
        stop.clear()
        record.clear()
        for item in (selector, demo_btn, refresh_btn):
            item.configure(state="disabled")
        connect_btn.configure(text="断开")
        note.set(f"正在连接 {port}")
        display({k: () for k in SIGNALS}, "")
        worker = Thread(target=capture, args=(port, stop, record, messages))
        worker.start()

    def poll():
        nonlocal worker
        try:
            while True:
                kind, value = messages.get_nowait()
                if kind == "plot":
                    display(*value)
                    continue
                if kind == "connected":
                    value = "已连接   " + value
                    record_btn.configure(state="normal")
                elif kind == "done":
                    worker = None
                    for item in (selector, demo_btn, refresh_btn):
                        item.configure(state="normal")
                    connect_btn.configure(text="连接", state="normal")
                    record_btn.configure(text="开始录制", state="disabled")
                note.set(value)
        except Empty:
            root.after(60, poll)

    def close():
        stop.set()
        if worker is None or not worker.is_alive():
            root.destroy()
        else:
            root.after(100, close)

    refresh_btn = ttk.Button(bar, text="刷新端口", command=refresh)
    connect_btn = ttk.Button(bar, text="连接", command=connect)
    record_btn = ttk.Button(bar, text="开始录制", command=toggle, state="disabled")
    demo_btn = ttk.Button(bar, text="离线样例", command=demo)
    for widget in (refresh_btn, connect_btn, record_btn, demo_btn):
        widget.pack(side="left", padx=4)
    canvas.bind("<Configure>", lambda _: draw(canvas, latest))
    root.protocol("WM_DELETE_WINDOW", close)
    refresh()
    poll()
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Test offline decoding without a display")
    if parser.parse_args().check:
        preview = Preview()
        for item in demo_blocks():
            preview.add(item)
        print(preview.summary())
    else:
        main()
