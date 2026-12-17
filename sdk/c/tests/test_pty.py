"""A POSIX PTY emulates a single XJ002. Never opens a physical serial port."""
import os
import pty
import select
import struct
import subprocess
import sys
import time
import unittest

MAC = bytes.fromhex("020000000001")
SN = b"02264800001"
EXE = sys.argv.pop(1)


def uplink(stream, payload):
    return struct.pack("<4sBB6sHIQH", b"NBU1", 1, stream, MAC, 0, 0, 0, len(payload)) + payload


class UsbTest(unittest.TestCase):
    def capture(self, legacy=False, mismatch=False, bad_code=False, seconds=1, stall=False):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        proc = subprocess.Popen([EXE, "usb", os.ttyname(slave), str(seconds),
                                 "right" if mismatch else "left"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        commands = []
        next_sample = None
        buffer = bytearray()
        deadline = time.monotonic() + seconds + 4
        while time.monotonic() < deadline:
            # The child can exit before the master consumes its final release.
            # Keep the slave open and drain queued bytes before checking the trace.
            exited = proc.poll() is not None
            if not exited and next_sample and time.monotonic() >= next_sample:
                seq += 1
                emg = emg[:2] + struct.pack("<HI", seq, seq*1000) + emg[8:]
                imu = bytearray(imu)
                struct.pack_into("<HI", imu, 3, seq, seq*1000)
                struct.pack_into("<I", imu, 300, seq*1000)
                os.write(master, uplink(1, emg) + (b"" if stall else uplink(2, imu)))
                next_sample += 1
            if not select.select([master], [], [], .05)[0]:
                if exited:
                    break
                continue
            buffer.extend(os.read(master, 4096))
            while len(buffer) >= 14:
                self.assertEqual(buffer[:5], b"NBC1\1")
                length = int.from_bytes(buffer[12:14], "little") + 14
                if len(buffer) < length:
                    break
                stream, dst, data = buffer[5], buffer[6:12], buffer[14:length]
                del buffer[:length]
                self.assertEqual(dst, MAC if commands else bytes(6))
                commands.append((stream, bytes(data)))
                if stream == 4:
                    msg = uplink(4, b"\1\1" + bytes(62))
                    os.write(master, b"noise" + msg[:9])
                    os.write(master, msg[9:])
                elif stream == 10 and data == b"\1\1":
                    status = struct.pack("<BBBi17s13s32s", 1, 1, 174, 3900, SN, MAC.hex().encode(), b"0.3.7")
                    os.write(master, uplink(10, status))
                elif stream == 10 and data[:2] == b"\1\x0f":
                    self.assertNotEqual(data[2:], bytes(4))
                    if not legacy:
                        extra = bytes((2, 3, 137 if bad_code else 28, 0))
                        os.write(master, uplink(10, data + extra + MAC))
                elif stream == 10 and data[:2] == b"\1\r":
                    self.assertTrue(legacy)
                    os.write(master, uplink(10, data + b"\3"))
                elif stream == 7 and data == b"\1\1":
                    emg = struct.pack("<BBHIB", 170, 2, 100, 123, 2) + bytes(54) + b"\x55"
                    imu = (struct.pack("<BBBHIB", 187, 7, 32, 200, 123, 1) + bytes(210) +
                           struct.pack("<4h", 32767, -10, 2, 3) + bytes(72) +
                           struct.pack("<IIB", 123, 120, 7) + bytes(81) + b"\x55")
                    os.write(master, uplink(1, emg) + uplink(2, imu))
                    seq = 200
                    next_sample = time.monotonic() + 1
                else:
                    self.assertEqual((stream, data), (7, b"\1\2"))
        out, err = proc.communicate(timeout=1)
        self.assertFalse(buffer, "Truncated USB command")
        self.assertNotIn(SN, out + err)
        if stall:
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(b"No IMU samples", err)
            self.assertEqual(commands[-1], (7, b"\1\2"))
        elif mismatch or bad_code:
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(out)
            self.assertNotIn((7, b"\1\1"), commands)
        else:
            self.assertEqual(proc.returncode, 0, err)
            self.assertIn(b"emg,*******0001,left,100,123", out)
            self.assertIn(b"32767,-10,2,3,120,7", out)
            self.assertIn(b"legacy" if legacy else b"code=0x1C", err)
            self.assertEqual(commands[-1], (7, b"\1\2"))
            if seconds > 4:
                self.assertGreaterEqual(commands.count((4, b"")), 2)

    def test_full_and_renew(self):
        self.capture(seconds=5)

    def test_legacy(self):
        self.capture(legacy=True)

    def test_stalled_imu(self):
        self.capture(seconds=5, stall=True)

    def test_wrong_side(self):
        self.capture(mismatch=True)

    def test_bad_code(self):
        self.capture(bad_code=True)


if __name__ == "__main__":
    unittest.main()
