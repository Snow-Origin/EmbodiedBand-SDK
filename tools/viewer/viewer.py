"""XJ002 USB preview. Recording runs on the reader thread before display decimation."""
import argparse
from collections import deque
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import datetime
from math import exp, sin, tau
from pathlib import Path
from queue import Empty, SimpleQueue
from random import Random
import struct
import tkinter as tk
from threading import Event, Thread
from time import monotonic

from embodiedband import Band, Recorder, ports
from embodiedband.usb import Decoder, UP

if __package__:
    from .charts import BG, BLUE, DIM, EDGE, GOLD, MINT, MONO, MUTED, PANEL, TEXT, Charts, label, rect
else:
    from charts import BG, BLUE, DIM, EDGE, GOLD, MINT, MONO, MUTED, PANEL, TEXT, Charts, label, rect

SIGNALS = ("emg", "imu")
RED = "#ff7886"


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
                    t = n / 1024
                    envelope = (0.03 + (0.62 + 0.37*sin(ch*0.75)) *
                                exp(-((t-0.27-0.035*sin(ch/3))/0.082)**2) +
                                (0.68 + 0.29*sin(ch+2))*exp(-((t-0.68)/0.108)**2) +
                                0.15*exp(-((t-0.88)/0.034)**2))
                    value = round(1800 * envelope * rng.uniform(-1, 1))
                    data.extend(value.to_bytes(3, "big", signed=True))
                data.append(85)
        else:
            stream = 2
            start = (seq - 64) * 10
            data = bytearray(struct.pack("<BBBHIB4x", 187, 6, 32, seq-64, start*1250, 10))
            for n in range(start, start+10):
                t = tau*n/410
                row = [round((820 + 150*sin(j)) * sin(t*(1.1 + j*0.13) + j*2.2)
                             + 150*sin(3*t + j) + 28*sin(13*t + j)) for j in range(9)]
                data.extend(struct.pack("<9hBB", *row, 0, 0))
            data.extend(bytes(80))
            for n in range(start, start+10):
                data.extend(struct.pack("<IIB", n*1250, n*1250, 3))
            data.append(85)
        yield from decoder.feed(UP.pack(b"NBU1", 1, stream, device, seq, 0, 0, len(data)) + data)
    if decoder.rejected:
        raise ValueError("Invalid synthetic preview")


def offsets_ms(times):
    """Relative device time for a short window of unsigned 32-bit timestamps."""
    return tuple(-((times[-1] - t) & 0xFFFFFFFF) / 1000 for t in times)


@dataclass(frozen=True)
class Snapshot:
    rows: dict
    times: dict
    counts: dict
    gaps: int
    rejected: int


class Preview:
    def __init__(self):
        self.rows = {key: deque(maxlen=1200) for key in SIGNALS}
        self.times = {key: deque(maxlen=1200) for key in SIGNALS}
        self.counts = dict.fromkeys(SIGNALS, 0)
        self.gaps = 0

    def add(self, block):
        if block.gap_before:
            self.gaps += 1
            self.rows[block.kind].clear()
            self.times[block.kind].clear()
        self.rows[block.kind].extend(block.values)
        self.times[block.kind].extend(block.device_time_us)
        self.counts[block.kind] += len(block.values)

    def snapshot(self, rejected=0):
        return Snapshot({k: tuple(v) for k, v in self.rows.items()},
                        {k: offsets_ms(v) for k, v in self.times.items()},
                        self.counts.copy(), self.gaps, rejected)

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
                    messages.put(("recording", f"正在录制到 {path}"))
                if recorder is not None:
                    if record.is_set():
                        recorder.write(block)
                    else:
                        files.close()
                        messages.put(("saved", saved(recorder)))
                        recorder = None
                preview.add(block)
                if monotonic() - last >= 0.08:
                    messages.put(("plot", preview.snapshot(band.rejected)))
                    last = monotonic()
            messages.put(("plot", preview.snapshot(band.rejected)))
        messages.put(("done", saved(recorder) if recorder else "已断开"))
    except Exception as error:
        messages.put(("error", f"采集中断，请检查端口及文件   {error}"))


def saved(recorder):
    result = "已保存" if all(recorder.counts.values()) else "数据不完整"
    return (f"{result}   {recorder.directory}    EMG {recorder.counts['emg']:,}"
            f"    IMU {recorder.counts['imu']:,}    序号不连续 {recorder.gaps}")


class Button(tk.Canvas):
    """Compact command with keyboard focus, hover and disabled states."""
    def __init__(self, parent, width, title, action, icon="", tone="default"):
        super().__init__(parent, width=width, height=40, bg=parent["bg"], highlightthickness=0)
        self.w, self.title, self.action = width, title, action
        self.icon, self.tone, self.enabled, self.over = icon, tone, True, False
        self.bind("<Enter>", lambda _: self.hover(True))
        self.bind("<Leave>", lambda _: self.hover(False))
        for event in ("<FocusIn>", "<FocusOut>"):
            self.bind(event, lambda _: self.paint())
        for event in ("<Button-1>", "<Return>", "<space>"):
            self.bind(event, lambda _: self.invoke())
        self.paint()

    def invoke(self):
        if self.enabled:
            self.action()

    def hover(self, value):
        self.over = value
        self.paint()

    def update_button(self, title, icon="", enabled=True, tone="default"):
        self.title, self.icon, self.enabled, self.tone = title, icon, enabled, tone
        self.paint()

    def paint(self):
        self.delete("all")
        self.configure(cursor="hand2" if self.enabled else "", takefocus=int(self.enabled))
        bg, fg, outline = ("#25364b" if self.over else "#172437", TEXT, "#304057")
        if self.tone == "primary":
            bg, fg, outline = ("#78f0d8" if self.over else MINT, "#082624", "")
        elif self.tone == "active":
            bg, fg, outline = "#143d3d", MINT, "#28665b"
        elif self.tone == "record":
            bg, fg, outline = "#482431", "#ff99a4", "#824250"
        if not self.enabled:
            bg, fg, outline = "#121d2b", "#728197", EDGE
        if self.focus_get() == self:
            outline = TEXT
        rect(self, 1, 1, self.w-1, 39, bg, 9, outline)
        center = self.w/2
        x = center - len(self.title)*7 - 6 if self.title else center
        icon = self.icon
        if icon == "port":
            label(self, 13, 20, self.title, fg, 14)
            self.create_line(self.w-25, 18, self.w-20, 23, self.w-15, 18, fill=MUTED, width=2)
            return
        if icon == "start":
            self.create_polygon(x-4, 14, x+5, 20, x-4, 26, fill=fg, outline="")
        elif icon == "stop":
            self.create_rectangle(x-5, 15, x+5, 25, fill=fg, outline="")
        elif icon == "record":
            self.create_oval(x-5, 15, x+5, 25, fill=RED if self.enabled else "#996071", outline="")
        elif icon == "pause":
            for dx in (-3, 3):
                self.create_line(x+dx, 14, x+dx, 26, width=3, fill=fg)
        elif icon == "demo":
            self.create_line(x-8, 21, x-5, 21, x-2, 14, x+2, 26, x+5, 19, x+8, 19, fill=fg, width=2)
        elif icon == "refresh":
            self.create_arc(x-7, 13, x+7, 27, start=45, extent=278, outline=fg, width=2, style="arc")
            self.create_polygon(x+6, 11, x+6, 18, x, 16, fill=fg)
        if self.title:
            label(self, center+(10 if icon else 0), 20, self.title, fg, 14, "bold", "center")


class Viewer:
    def __init__(self, root):
        self.root = root
        root.title("EmbodiedBand Viewer   /   XJ002")
        root.configure(bg=BG)
        root.minsize(960, 640)
        w = min(1360, root.winfo_screenwidth()-50)
        h = min(888, root.winfo_screenheight()-95)
        root.geometry(f"{w}x{h}")
        self.stop, self.record, self.messages = Event(), Event(), SimpleQueue()
        self.worker = None
        self.port = ""
        self.available = []
        self.mode = "未连接"
        self.paused = False
        self.latest = Preview().snapshot()
        self.recording = False
        self.started = None
        bar = tk.Frame(root, bg=PANEL, height=74)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        brand = tk.Canvas(bar, width=295, height=54, highlightthickness=0, bg=PANEL)
        brand.pack(side="left", padx=(20, 0))
        rect(brand, 1, 7, 41, 47, MINT, 11)
        for i, height in enumerate((4, 9, 15, 8, 4)):
            x = 9 + 6*i
            brand.create_line(x, 27-height, x, 27+height, fill="#0d3040", width=3, capstyle="round")
        label(brand, 54, 26, "EmbodiedBand", size=22, weight="bold", family="Segoe UI")
        rect(brand, 228, 15, 287, 39, "#21334b", 6)
        label(brand, 258, 27, "XJ002", "#bdd3ee", 14, "bold", "center", MONO)
        self.rec_btn = Button(bar, 116, "开始录制", self.toggle_record, "record")
        self.connect_btn = Button(bar, 96, "连接", self.connect, "start", "primary")
        self.refresh_btn = Button(bar, 42, "", self.refresh, "refresh")
        self.select_btn = Button(bar, 143, "USB 端口", self.select, "port")
        self.port_menu = tk.Menu(root, tearoff=False, font=("Segoe UI", -15))
        self.demo_btn = Button(bar, 116, "离线样例", self.demo, "demo")
        for btn, pad in ((self.rec_btn, 20), (self.connect_btn, 10), (self.refresh_btn, 16),
                         (self.select_btn, 6), (self.demo_btn, 20)):
            btn.pack(side="right", padx=(0, pad))
        strip = tk.Frame(root, bg=BG, height=68)
        strip.pack(fill="x", padx=20)
        strip.pack_propagate(False)
        self.pause_btn = Button(strip, 116, "暂停显示", self.toggle_pause, "pause")
        self.pause_btn.pack(side="right")
        self.stats = tk.Canvas(strip, height=68, bg=BG, highlightthickness=0)
        self.stats.pack(side="left", fill="both", expand=True)
        self.stats.bind("<Configure>", lambda _: self.draw_stats())
        self.footer = tk.Canvas(root, height=46, bg=BG, highlightthickness=0)
        self.footer.pack(side="bottom", fill="x", padx=20)
        self.footer.bind("<Configure>", lambda _: self.draw_footer())
        self.charts = Charts(root)
        self.charts.pack(fill="both", expand=True, padx=20)
        self.info = "请选择腕带端口，或点击「离线样例」查看合成波形"
        self.available = ports()
        self.update_controls()
        self.charts.show(self.latest)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def draw_footer(self):
        c = self.footer
        c.delete("all")
        width = c.winfo_width()
        if width < 50:
            return
        detail = "相对时间 / ms     ·     整数码值     ·     EMG 各通道独立缩放"
        if width < 1100 or len(self.info) > 50:
            detail = "时间 / ms    ·    整数码值"
        label(c, width-1, 22, detail, DIM, 13, anchor="e")
        color = RED if self.recording or self.mode == "采集中断" else MUTED
        label(c, 1, 22, self.info, color, 13, width=max(100, width-(360 if len(detail)>30 else 205)))

    def draw_stats(self):
        c, snap = self.stats, self.latest
        c.delete("all")
        w = c.winfo_width()
        if w < 200:
            return
        status, color = self.mode, DIM
        if self.recording:
            minutes, seconds = divmod(int(monotonic()-self.started), 60)
            status, color = f"录制中  {minutes:02}:{seconds:02}", RED
        elif self.mode == "已连接":
            status, color = "USB 已连接", MINT
        elif self.mode == "离线样例":
            status, color = "离线样例", BLUE
        elif self.mode == "采集中断":
            color = RED
        width = min(170, w*0.18)
        c.create_oval(3, 29, 13, 39, fill=color, outline="")
        label(c, 23, 34, status, color, 15, "bold")
        items = (("EMG 样本", snap.counts["emg"]), ("IMU 样本", snap.counts["imu"]),
                 ("序号不连续", snap.gaps), ("拒收帧", snap.rejected))
        for i, (name, number) in enumerate(items):
            x = width + i*(w-width)/4
            c.create_line(x, 24, x, 44, fill=EDGE)
            label(c, x+16, 34, name, MUTED, 13)
            label(c, x+(95 if i < 3 else 74), 34, f"{number:,}", GOLD if i>=2 and number else TEXT,
                  17 if w > 950 else 14, "bold", family=MONO)

    def update_controls(self):
        idle = self.worker is None
        active = self.mode == "已连接"
        self.demo_btn.update_button("离线样例", "demo", idle,
                                    "active" if self.mode == "离线样例" else "default")
        self.select_btn.update_button(self.port or "USB 端口", "port", idle)
        self.refresh_btn.update_button("", "refresh", idle)
        self.connect_btn.update_button("连接" if idle else "断开", "start" if idle else "stop",
                                       self.mode != "正在断开", "primary" if idle else "default")
        self.rec_btn.update_button("停止录制" if self.record.is_set() else "开始录制",
                                   "stop" if self.record.is_set() else "record",
                                   active and self.recording == self.record.is_set(),
                                   "record" if self.record.is_set() else "default")
        self.pause_btn.update_button("继续显示" if self.paused else "暂停显示",
                                     "start" if self.paused else "pause", active,
                                     "active" if self.paused else "default")
        self.draw_stats()
        self.draw_footer()

    def refresh(self):
        self.available = ports()
        if self.port not in self.available:
            self.port = ""
        self.info = (f"检测到 {len(self.available)} 个串口，请选择腕带对应的 USB 端口"
                     if self.available else "未发现串口，请检查 Type-C 数据线和手环开机状态")
        self.update_controls()

    def select(self):
        self.refresh()
        if not self.available:
            return
        menu = self.port_menu
        menu.delete(0, "end")
        for port in self.available:
            menu.add_command(label=port, command=lambda value=port: self.choose(value))
        menu.tk_popup(self.select_btn.winfo_rootx(), self.select_btn.winfo_rooty()+40)

    def choose(self, port):
        self.port = port
        self.info = f"已选择 {port}，确认是腕带端口后点击「连接」"
        self.update_controls()

    def demo(self):
        preview = Preview()
        for block in demo_blocks():
            preview.add(block)
        self.latest = preview.snapshot()
        self.mode = "离线样例"
        self.info = "合成波形，仅用于演示。两组时间轴分别以各自最新采样点为零。"
        self.charts.show(self.latest)
        self.update_controls()

    def toggle_pause(self):
        self.paused = not self.paused
        self.charts.paused = self.paused
        self.charts.show(self.latest)
        self.update_controls()

    def toggle_record(self):
        if self.record.is_set():
            self.record.clear()
            self.info = "正在保存录制文件…"
        else:
            self.record.set()
            self.info = "正在等待下一包数据…"
        self.update_controls()

    def connect(self):
        if self.worker is not None:
            self.stop.set()
            self.mode = "正在断开"
            self.update_controls()
            return
        if not self.port or self.port not in ports():
            self.refresh()
            return
        self.stop.clear()
        self.record.clear()
        self.mode = "正在连接"
        self.info = f"正在连接 {self.port}，请保持腕带为 USB 有线模式"
        self.latest = Preview().snapshot()
        self.charts.show(self.latest)
        self.worker = Thread(target=capture, args=(self.port, self.stop, self.record, self.messages))
        self.worker.start()
        self.update_controls()

    def poll(self):
        # Coalesce display updates. The worker writes every sample before publishing a snapshot.
        dirty = False
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "plot":
                    self.latest = value
                    dirty = True
                    continue
                self.info = value
                if kind == "connected" and not self.stop.is_set():
                    self.mode = "已连接"
                    self.info = f"USB 有线   /   {value}     暂停显示时仍会采集和录制。"
                elif kind == "recording":
                    self.recording, self.started = True, monotonic()
                elif kind == "saved":
                    self.recording = False
                elif kind in ("done", "error"):
                    self.worker = None
                    self.record.clear()
                    self.paused = self.recording = False
                    self.charts.paused = False
                    self.mode = "采集中断" if kind == "error" else "已断开"
                    dirty = True
                self.update_controls()
        except Empty:
            pass
        if dirty:
            self.draw_stats()
            if not self.paused:
                self.charts.show(self.latest)
        self.root.after(50, self.poll)

    def close(self):
        self.stop.set()
        if self.worker is None or not self.worker.is_alive():
            self.root.destroy()
        else:
            self.root.after(100, self.close)


def main():
    root = tk.Tk()
    Viewer(root)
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
