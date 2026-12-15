"""Tk signal panels. Plot coordinates stay local to each sensor's time base."""
import tkinter as tk
from math import floor, log10

BG = "#0a101b"
PANEL = "#111c2b"
EDGE = "#233349"
GRID = "#1d3044"
TEXT = "#eff5ff"
MUTED = "#9cb0c9"
DIM = "#7f96b2"
MINT = "#4ae1c5"
BLUE = "#72adff"
GOLD = "#ffbc72"
AXES = (MINT, BLUE, GOLD)
UI = "Microsoft YaHei UI"
MONO = "Consolas"


def label(c, x, y, text, color=TEXT, size=14, weight="normal", anchor="w", family=UI, **kw):
    return c.create_text(x, y, text=text, fill=color, font=(family, -size, weight),
                         anchor=anchor, **kw)


def rect(c, x, y, right, bottom, fill, radius=8, outline="", **kw):
    r = radius
    return c.create_polygon(x+r, y, right-r, y, right, y, right, y+r,
                            right, bottom-r, right, bottom, right-r, bottom,
                            x+r, bottom, x, bottom, x, bottom-r,
                            x, y+r, x, y, smooth=True, fill=fill, outline=outline, **kw)


def ticks(span, divisions):
    """Keep the origin at the newest sample and prefer readable millisecond marks."""
    if span <= 0:
        return ()
    unit = 10 ** floor(log10(span / divisions))
    spacing = min((unit * step for step in (1, 2, 2.5, 5, 10)),
                  key=lambda step: abs(span / step - divisions))
    return tuple(i*spacing for i in range(int(span/spacing)+1))


def axis(c, times, left, right, top, bottom, divisions):
    """Return x coordinates in device time. Do not stretch unequal sample intervals."""
    span = -times[0] if times else 0
    marks = ticks(span, divisions) if span else range(divisions+1)
    for tick in marks:
        x = round(right - tick*(right-left)/(span or divisions))
        c.create_line(x, top, x, bottom, fill=GRID)
        if span:
            value = f"{-tick:g}" if tick else "0 ms"
            label(c, x, bottom+16, value, DIM, 12, anchor="e" if not tick else "center", family=MONO)
    if span:
        return [right + t*(right-left)/span for t in times]
    return [right] * len(times)


def trace(c, xs, values, y, scale, color, width=1):
    if len(xs) >= 2:
        points = [(x, y - value*scale) for x, value in zip(xs, values)]
        c.create_line(points, fill=color, width=width, joinstyle="round")


class Charts(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, bg=BG, highlightthickness=0, height=1, width=1)
        self.snapshot = None
        self.group = 0
        self.selected = None
        self.targets = []
        self.paused = False
        self.bind("<Configure>", lambda _: self.redraw())
        self.bind("<Button-1>", self.click)
        self.bind("<Motion>", self.hover)

    def pick(self, event):
        for x0, y0, x1, y1, action in self.targets:
            if x0 <= event.x < x1 and y0 <= event.y < y1:
                return action
        return None

    def hover(self, event):
        cursor = "hand2" if self.pick(event) else ""
        if self.cget("cursor") != cursor:
            self.configure(cursor=cursor)

    def click(self, event):
        action = self.pick(event)
        if action:
            kind, value = action
            if kind == "group":
                self.group, self.selected = value, None
            else:
                self.selected = value if self.selected is None else None
            self.redraw()

    def show(self, snapshot):
        self.snapshot = snapshot
        self.redraw()

    def redraw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if self.snapshot is None or w < 300 or h < 220:
            return
        self.delete("all")
        self.targets.clear()
        split = round(w * 0.64)
        for left, right in ((1, split-7), (split+7, w-1)):
            rect(self, left, 1, right, h-1, PANEL, 14, EDGE)
            self.create_line(left+1, 57, right-1, 57, fill=EDGE)
        self.emg(split-7, h)
        self.imu(split+7, w-1, h)

    def emg(self, right, h):
        snap = self.snapshot
        rows = snap.rows["emg"]
        source = ("全部", "01 – 08", "09 – 16")
        label(self, 22, 29, "肌电信号", size=17, weight="bold")
        label(self, 105, 30, "EMG", MINT, 15, "bold", family=MONO)
        if self.paused:
            label(self, 155, 30, "显示已暂停", GOLD, 13, "bold")
        elif right > 655:
            label(self, 155, 30, "16 通道", DIM, 13)
        width = 70 if right > 600 else 58
        start = right-18-3*width
        rect(self, start-3, 11, right-15, 47, BG, 8)
        for index, name in enumerate(source):
            x = start + index*width
            active = self.group == index and self.selected is None
            if active:
                rect(self, x, 14, x+width, 44, "#18433f", 6)
            label(self, x+width/2, 29, name, MINT if active else MUTED, 13,
                  "bold" if active else "normal", "center")
            self.targets.append((x, 12, x+width, 46, ("group", index)))
        channels = (range(16), range(8), range(8, 16))[self.group]
        if self.selected is not None:
            channels = [self.selected]
        top, bottom, left, end = 91, h-36, 82, right-88
        label(self, 20, 75, "通道", DIM, 12)
        hint = "点击波形放大通道" if self.selected is None else "再次点击返回多通道"
        label(self, left, 75, hint, DIM, 12)
        label(self, right-20, 75, "暂停时码值" if self.paused else "最新码值", DIM, 12, anchor="e")
        xs = axis(self, snap.times["emg"], left, end, top, bottom, 6 if end-left > 500 else 4)
        step = (bottom-top)/len(channels)
        for n, ch in enumerate(channels):
            y = top + (n+0.5)*step
            self.create_line(left, y, end, y, fill="#293a4e")
            if n and n % 4 == 0:
                self.create_line(16, y-step/2, right-16, y-step/2, fill=GRID)
            self.targets.append((12, y-step/2, right-12, y+step/2, ("channel", ch)))
            label(self, 20, y, f"CH {ch+1:02}", MUTED, 14 if step >= 26 else 12,
                  "bold", family=MONO)
            if not rows:
                continue
            values = [row[ch] for row in rows]
            lo, hi = min(values), max(values)
            center = (hi+lo)/2
            scale = step*0.78/max(1, hi-lo)
            trace(self, xs, values, y+center*scale, scale, MINT)
            label(self, right-20, y, str(values[-1]), TEXT, 14 if step >= 26 else 12,
                  anchor="e", family=MONO)
            if self.selected is not None and hi != lo:
                for low, number in enumerate((hi, lo)):
                    label(self, left-9, y+(low-0.5)*step*0.78, str(number),
                          DIM, 13, anchor="e", family=MONO)
        if not rows:
            label(self, (end+left)/2, (top+bottom)/2, "等待肌电数据", MUTED, anchor="center")

    def imu(self, x0, right, h):
        snap = self.snapshot
        rows = snap.rows["imu"]
        left, end = x0+21, right-21
        label(self, left, 29, "惯性测量", size=17, weight="bold")
        label(self, left+84, 30, "IMU", BLUE, 15, "bold", family=MONO)
        for i, color in enumerate(AXES):
            x = end-105+i*44
            self.create_oval(x-4, 26, x+4, 34, fill=color, outline="")
            label(self, x+10, 30, "XYZ"[i], TEXT, 15, "bold", family=MONO)
        step = (h-58)/3
        names = (("加速度", "ACC"), ("角速度", "GYR"), ("磁场", "MAG"))
        for group, (title, code) in enumerate(names):
            y = 58 + group*step
            if group:
                self.create_line(left, y, end, y, fill=EDGE)
            label(self, left, y+24, title, TEXT, 15, "bold")
            label(self, left+56, y+25, code, DIM, 13, family=MONO)
            top, bottom = y+46, y+step-35
            xs = axis(self, snap.times["imu"], left, end, top, bottom, 4)
            for i in range(5):
                gy = top + i*(bottom-top)/4
                self.create_line(left, gy, end, gy, fill="#32455e" if i == 2 else GRID)
            if not rows:
                label(self, (left+end)/2, (top+bottom)/2, "等待数据", MUTED, anchor="center")
                continue
            columns = list(zip(*(row[group*3:group*3+3] for row in rows)))
            peak = max(1, max(max(max(v), -min(v)) for v in columns))
            for i, (values, color) in enumerate(zip(columns, AXES)):
                trace(self, xs, values, (top+bottom)/2, (bottom-top)*0.45/peak, color, 2)
                dx = min(76, (end-left-87)/3)
                label(self, end-(2-i)*dx, y+24, f"{values[-1]:+d}", color, 14, "bold",
                      anchor="e", family=MONO)
