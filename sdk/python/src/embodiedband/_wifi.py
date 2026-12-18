"""V1.68 live UDP. Bind all input sockets before accepting a lease."""
from queue import Empty, Full, Queue
import re
from threading import Event, Thread
from select import select
import socket
from time import monotonic, perf_counter_ns

from ._wifi_replay import WifiReceiver

from ._radio import Radio, address_bytes
from .device import DeviceInfo

DISCOVERY = 3399
CONTROL = 3335
STREAMS = {3333: 1, 3334: 2, 3340: 3}


def _bind(port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024*1024)
        sock.bind(("", port))
        return sock
    except BaseException:
        sock.close()
        raise


def scan(timeout):
    found = {}
    with _bind(DISCOVERY) as sock:
        end = monotonic()+timeout
        while monotonic() < end:
            if not select([sock], [], [], max(0, end-monotonic()))[0]:
                break
            data, _ = sock.recvfrom(65535)
            match = re.fullmatch(rb"EMG_DEVICE_V2\|([0-9A-F]{12})", data)
            if match:
                try:
                    mac = address_bytes(match[1].decode())
                except ValueError:
                    continue
                found[mac] = DeviceInfo("", mac.hex(), transport="wifi")
    return list(found.values())


class Router:
    """One socket owner for one or two selected peers. Only the reader mutates routes."""
    def __init__(self, links):
        self.targets = {b"EMG_DEVICE_V2|" + w.mac.hex().upper().encode(): w for w in links}
        self.routes = {}
        self.renewed = {}
        # Allow control replies during pair verification. Start both data paths together.
        self.streaming = len(self.targets) == 1
        self.sockets = {}
        self.stop = Event()
        self.thread = None
        self.error = None

    def __enter__(self):
        return self.start()

    def start(self):
        try:
            for port in (*STREAMS, 0, DISCOVERY):
                self.sockets[port] = _bind(port)
            for link in self.targets.values():
                link.router = self
            self.thread = Thread(target=self._run, name="XJ002-UDP", daemon=True)
            self.thread.start()
            return self
        except BaseException:
            self.close()
            raise

    def _run(self):
        try:
            while not self.stop.is_set():
                ready = select(list(self.sockets.values()), [], [], .02)[0]
                for port, sock in self.sockets.items():
                    if sock in ready:
                        self._dispatch(port, *sock.recvfrom(65535))
        except OSError as exc:
            self.error = exc
        finally:
            for link in self.targets.values():
                link.ready.set()

    def _dispatch(self, port, data, peer):
        ip = peer[0]
        link = self.routes.get(ip)
        if link and monotonic() - self.renewed[ip] >= 6:
            link.error = ConnectionError("Expired Wi-Fi lease. Reconnect for a new session.")
            return
        if port == DISCOVERY:
            selected = self.targets.get(data)
            reused_ip = (link and selected is not link
                         and re.fullmatch(rb"EMG_DEVICE_V2\|[0-9A-F]{12}", data))
            if reused_ip or (selected and selected.ip not in (None, ip)):
                raise ConnectionError("Ambiguous wristband IP or address changed. Reconnect both devices.")
            if selected:
                self.sockets[DISCOVERY].sendto(b"EMG_HOST_V1", peer)
                self.routes[ip] = selected
                self.renewed[ip] = monotonic()
                selected.ip = ip
                selected.ready.set()
            return
        if link is None or link.error:
            return
        if port == 0:
            if peer[1] != CONTROL or data[:4] not in (b"XJHG", b"XJHC"):
                return
            stream = 14 if data[:4] == b"XJHC" else 13
            data = data[4:]
        elif not self.streaming:
            return
        elif len(data) <= 4096:
            stream = STREAMS[port]
        else:
            link.rejected += 1
            return
        try:
            link.incoming.put_nowait((stream, data, peer, perf_counter_ns() // 1000))
        except Full:
            link.error = ConnectionError("UDP consumer too slow. Restart this session.")

    def close(self):
        self.stop.set()
        if self.thread and self.thread.ident is not None:
            self.thread.join()
        for sock in self.sockets.values():
            sock.close()
        self.sockets.clear()

    def __exit__(self, *args):
        self.close()


class Wifi(Radio):
    def __init__(self, *args):
        super().__init__(*args)
        self.ip = self.router = self.error = None
        self.ready = Event()
        self.incoming = Queue(maxsize=1024)
        self.owned = False
        self.receiver = WifiReceiver(self.nack)

    @property
    def sockets(self):
        return self.router.sockets if self.router else {}

    def open(self):
        if self.router is None:
            self.owned = True
            Router([self]).start()
        if not self.ready.wait(6):
            raise TimeoutError("No matching Wi-Fi announcement on UDP 3399")
        self._check()

    def _check(self):
        if self.router.error or self.error:
            raise self.router.error or self.error

    def packets(self):
        self._check()
        try:
            stream, data, peer, self.received = self.incoming.get(timeout=.02)
        except Empty:
            return []
        if stream == 3:
            self.sync_peer = peer
        return [(stream, data)]

    def read(self, clock):
        for stream, data in self.packets():
            if stream == 3 and clock:
                reply = clock.handle(data, self.received)
                if reply:
                    self.sync(reply)
            elif stream in (1, 2):
                return self.receiver.feed(stream, data, monotonic(), clock, self.received)
        return self.receiver.flush(monotonic())

    def request_hand(self, version, request):
        magic = b"XJHC" if version == 2 else b"XJHG"
        self.sockets[0].sendto(magic + request + self.mac, (self.ip, CONTROL))

    def sync(self, data):
        self.sockets[3340].sendto(data, self.sync_peer)

    def control(self, data):
        self.sockets[0].sendto(data, (self.ip, CONTROL))

    def nack(self, data):
        port = 3333 if data[2] == 1 else 3334
        self.sockets[port].sendto(data, (self.ip, CONTROL))

    def close(self):
        if self.owned and self.router:
            self.router.close()
