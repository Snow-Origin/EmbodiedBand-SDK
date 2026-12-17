"""Exercise the browser bridge with SDK USB frames, never physical serial ports."""
import http.client
import json
from pathlib import Path
import runpy
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_capture import Port, motion
from test_usb import frame, raw
from embodiedband import Band, Block

bridge = runpy.run_path(str(Path(__file__).resolve().parents[3]/"examples/python/10_live_motion.py"))
windows = bridge["windows"]


class Port2k(Port):
    def read(self, size):
        if self.data:
            return super().read(size)
        # Cross the uint32 microsecond boundary in the first 100 ms window.
        t = (2**32 - 50000 + self.n*500) % 2**32
        data = frame(1, raw(self.n,t))
        if self.n % 10 == 0:
            data += frame(2, motion(t, self.n//10))
        self.n += 1
        return data


class LiveMotion(unittest.TestCase):
    def test_live_page(self):
        for lang, locale in (("zh", "zh-CN"), ("en", "en")):
            with self.subTest(lang=lang):
                page = bridge["live_page"](lang)
                self.assertIn(f'<html lang="{locale}">', page)
                self.assertIn('src="data:image/png;base64,', page)
                self.assertIn('src="data:video/webm;base64,', page)
                self.assertIn("function forcePlayer(", page)
                self.assertIn("function usbPlayer(", page)
                self.assertIn("const demo = ", page)
                self.assertNotRegex(page, r'<script src=|<link rel="stylesheet"|https?://|\{\{[A-Z]+\}\}')

    def test_real_decoder_windows(self):
        port = Port2k()
        with patch("serial.Serial",return_value=port), Band.connect(port="SIM") as band:
            frames = list(windows(band))
        self.assertTrue(port.closed)
        self.assertEqual(len(frames),100)
        for i,part in enumerate(frames):
            self.assertEqual((part["index"],part["gaps"],part["rejected"]),(i,0,0))
            self.assertEqual((part["emgHz"],part["imuHz"]),(2000,200))
            self.assertEqual((len(part["emg"]),len(part["imu"])),(200,20))
            self.assertEqual(part["emg"][-1][0],99500)
            self.assertEqual(part["emg"][0][1][0],-8388608)
            self.assertEqual(part["emg"][0][1][15],8388607)

    def test_rate_gap_and_time_error(self):
        blocks = [Block("emg",0,tuple(range(0,101000,1000)),((3,)*16,)*101,True),
                  Block("imu",0,tuple(range(0,101000,2000)),((0,0,0,3,4,0,0,0,0),)*51),
                  Block("emg",101,(99000,),((3,)*16,))]
        feed=windows(SimpleNamespace(stream=lambda: iter(blocks),rejected=2))
        first=next(feed)
        self.assertEqual((first["emgHz"],first["imuHz"],first["gaps"],first["rejected"]),(1000,500,1,2))
        self.assertEqual(first["imu"][0],(0,5))
        with self.assertRaises(ValueError):
            next(feed)

    def test_http_port_is_explicit(self):
        with bridge["MotionServer"]("demo") as server, patch("serial.Serial") as serial, patch(
                "serial.tools.list_ports.comports",return_value=[SimpleNamespace(device="SIM")]):
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                def request(method,action,port="SIM",origin=server.origin):
                    conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                    try:
                        conn.request(method,server.prefix+action,json.dumps({"port":port}),
                                     {"Content-Type":"application/json","Origin":origin})
                        res=conn.getresponse()
                        return res.status,res.read()
                    finally:
                        conn.close()
                self.assertEqual(json.loads(request("GET","ports")[1]),["SIM"])
                self.assertEqual(request("GET","stream")[0],404)
                self.assertEqual(request("POST","stream",origin="https://example.org")[0],403)
                self.assertEqual(request("POST","stream","NO")[0],400)
                with server.busy:
                    self.assertEqual(request("POST","stream")[0],409)
                serial.assert_not_called()
                serial.return_value=Port2k()
                status,body=request("POST","stream")
                self.assertEqual(status,200)
                records=[json.loads(line) for line in body.splitlines()]
                self.assertEqual(len(records),101)
                self.assertEqual(records[-1],{"done":True})
                self.assertTrue(serial.return_value.closed)
            finally:
                server.shutdown()
                thread.join(3)
