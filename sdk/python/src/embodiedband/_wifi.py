"""V1.68 live UDP. Bind all input sockets before accepting a lease."""
import re
from select import select
import socket
from time import monotonic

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


class Wifi(Radio):
    def open(self):
        self.sockets = {}
        self.ip = None
        self.announcement = b"EMG_DEVICE_V2|" + self.mac.hex().upper().encode()
        for port in (*STREAMS, 0, DISCOVERY):
            self.sockets[port] = _bind(port)
        deadline = monotonic()+6
        while not self.ip:
            self.packets()
            if monotonic() >= deadline:
                raise TimeoutError("No matching Wi-Fi announcement on UDP 3399")

    def packets(self):
        ready = select(list(self.sockets.values()), [], [], .02)[0]
        out = []
        for port, sock in self.sockets.items():
            if sock not in ready:
                continue
            data, peer = sock.recvfrom(65535)
            if port == DISCOVERY:
                if data == self.announcement and self.ip in (None, peer[0]):
                    sock.sendto(b"EMG_HOST_V1", peer)
                    self.ip = peer[0]
                continue
            if peer[0] != self.ip:
                continue
            if port == 0:
                if peer[1] == CONTROL and data[:4] in (b"XJHG", b"XJHC"):
                    out.append((14 if data[:4] == b"XJHC" else 13, data[4:]))
            elif len(data) <= 4096:
                if port == 3340:
                    self.sync_peer = peer
                out.append((STREAMS[port], data))
            else:
                self.rejected += 1
        return out

    def request_hand(self, version, request):
        magic = b"XJHC" if version == 2 else b"XJHG"
        self.sockets[0].sendto(magic + request + self.mac, (self.ip, CONTROL))

    def sync(self, data):
        self.sockets[3340].sendto(data, self.sync_peer)

    def nack(self, data):
        self.sockets[0].sendto(data, (self.ip, CONTROL))

    def close(self):
        for sock in self.sockets.values():
            sock.close()
        self.sockets.clear()
