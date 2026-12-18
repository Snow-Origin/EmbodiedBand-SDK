"""Bleak adapter. Keep the OS event loop alive while callers consume synchronous blocks."""
import asyncio
import queue
import threading
from time import monotonic

from ._radio import Fragments, Radio, address_bytes, ble_info, identity
from .device import DeviceInfo


def uuid(index):
    return f"6a1600{index:02x}-47d8-4a10-92e5-b386aa160006"


def _backend():
    try:
        import bleak
    except ImportError as exc:
        raise ImportError("Install the BLE extra with pip install 'embodiedband[ble]'") from exc
    return bleak


async def _devices(timeout):
    return await _backend().BleakScanner.discover(timeout=timeout, service_uuids=[uuid(1)])


def scan(timeout):
    return [DeviceInfo("", address_bytes(device.address).hex(), transport="ble")
            for device in asyncio.run(_devices(timeout))]


async def request_ble_mode(address, mode, *, pair=False):
    """Request a temporary mode from an idle BLE band. Completion means ATT acceptance only."""
    target = address_bytes(address)
    modes = {"wifi": 0, "ble": 2, "usb": 3}
    if mode not in modes:
        raise ValueError("Select usb, ble or wifi")
    devices = await _devices(5)
    matches = [d for d in devices if address_bytes(d.address) == target]
    if len(matches) != 1:
        raise ConnectionError("Expected one advertising band at the specified BLE address")
    async with _backend().BleakClient(matches[0], timeout=10) as client:
        if client.services.get_characteristic(uuid(11)) is None:
            raise NotImplementedError("Firmware has no temporary mode characteristic 0B")
        ble_info(bytes(await asyncio.wait_for(client.read_gatt_char(uuid(4)), 4)))
        if pair:
            if await asyncio.wait_for(client.pair(), 60) is False:
                raise ConnectionError("BLE pairing failed")
        try:
            await asyncio.wait_for(client.write_gatt_char(uuid(11), bytes([1, modes[mode]]),
                                                          response=True), 10)
        except Exception as exc:
            raise ConnectionError("No confirmed reply. Check pairing and the device mode before retrying.") from exc


class Ble(Radio):
    def open(self):
        self.ready = threading.Event()
        self.stop = threading.Event()
        self.incoming = queue.Queue(maxsize=512)
        self.failure = None
        self.worker = threading.Thread(target=self._run, daemon=True, name="XJ002-BLE")
        self.worker.start()
        if not self.ready.wait(32):
            raise TimeoutError("BLE setup timed out")
        self._check()

    def _check(self):
        if self.failure is not None:
            if isinstance(self.failure, ImportError):
                raise self.failure
            raise ConnectionError(f"BLE session ended: {self.failure}") from self.failure

    def _run(self):
        try:
            asyncio.run(self._session())
        except Exception as exc:
            self.failure = exc
        finally:
            self.ready.set()

    async def _session(self):
        devices = await _devices(4)
        device = next((d for d in devices if address_bytes(d.address) == self.mac), None)
        if not device:
            raise TimeoutError("Selected BLE address not advertising the XJ002 service")
        self.loop = asyncio.get_running_loop()
        async with _backend().BleakClient(device, timeout=6) as client:
            self.client = client
            get = client.services.get_characteristic

            async def read(index):
                return bytes(await asyncio.wait_for(client.read_gatt_char(uuid(index)), 3))

            ble_info(await read(4))
            for version in (2, 1):
                if get(uuid(8+version)) is not None:
                    identity(self.info, await read(8+version), version)
                    break
            self.has_sync = get(uuid(5)) is not None
            self.fragments = None
            for index, stream in ([(5, 3)] if self.has_sync else []) + [(2, 1), (3, 2)]:
                await asyncio.wait_for(client.start_notify(
                    uuid(index), lambda _, data, s=stream: self._notify(s, bytes(data))), 3)
            deadline = monotonic()+12
            while not self.stop.is_set():
                current = ble_info(await read(4))
                if current:
                    break
                if monotonic() >= deadline:
                    raise TimeoutError("BLE subscription, MTU or sensors not ready")
                await asyncio.sleep(.2)
            else:
                return
            self.fragments = Fragments(current[1])
            self.info.emg_ready = self.info.imu_ready = True
            self.ready.set()
            check_at = monotonic()+2
            while not self.stop.is_set():
                if not client.is_connected:
                    raise ConnectionError("Disconnected")
                if monotonic() >= check_at:
                    if ble_info(await read(4)) != current:
                        raise ConnectionError("BLE session changed")
                    check_at = monotonic()+2
                await asyncio.sleep(.03)
            self.fragments = None

    def _notify(self, stream, data):
        if not self.fragments or self.stop.is_set():
            return
        try:
            if stream != 3:
                data = self.fragments.feed(stream, data, monotonic())
            if data is not None:
                self.incoming.put_nowait((stream, data))
        except ValueError:
            self.rejected += 1
        except queue.Full:
            self.failure = BufferError("BLE consumer too slow")
            self.stop.set()

    def packets(self):
        self._check()
        try:
            return [self.incoming.get(timeout=.03)]
        except queue.Empty:
            return []

    def sync(self, data):
        if self.has_sync:
            future = asyncio.run_coroutine_threadsafe(
                self.client.write_gatt_char(uuid(5), data, response=False), self.loop)
            future.result(timeout=1)

    def close(self):
        self.stop.set()
        self.worker.join(timeout=10)
