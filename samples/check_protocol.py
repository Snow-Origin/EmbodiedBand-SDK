"""Rebuild and compare synthetic V1.68 frames offline. Uses only the standard library."""
import json
from pathlib import Path
from struct import pack, unpack_from
from zlib import crc32

HERE = Path(__file__).resolve().parent
STA = bytes.fromhex("02 00 00 00 00 01")
BLE = bytes.fromhex("02 00 00 00 00 02")
TOKEN = pack("<I", 0x12345678)


def down(stream, addr, data):
    return pack("<4sBB6sH", b"NBC1", 1, stream, addr, len(data)) + data


def up(stream, addr, data):
    return pack("<4sBB6sHIQH", b"NBU1", 1, stream, addr, 3, 114000, 114050, len(data)) + data


def fragments(magic, data):
    seq, = unpack_from("<H", data, 2 if magic == 0xF2 else 3)
    return {f"notify_{magic:02X}_{i}": pack("<BBHHHI", magic, i, seq, len(data), start,
                                            crc32(data)) + data[start:start+232]
            for i, start in enumerate(range(0, len(data), 232))}


def frames():
    usb, _ = [bytes.fromhex(line) for line in (HERE/"session-01.hex").read_text().splitlines()]
    block = usb[32:-4]
    if (usb[28:32] != b"R6F2" or usb[-4:] != pack("<I", crc32(block))
            or block[:2] != b"\x11\x10" or len(block) != 235):
        raise ValueError("Expected the 16-sample R6F2 fixture with uncompressed timestamps")
    # ER v3 has an explicit shared STATUS rather than the compact default flag.
    payload = block[10:40] + bytes.fromhex("C0 00 00 C0 00 00") + block[40:]
    er = b"ER\x03\x05\x10\x10" + pack("<H", len(payload)+20) + block[2:8]
    er += bytes(4) + block[8:10] + payload
    er = er[:14] + pack("<I", crc32(er)) + er[18:]
    # 20 stationary zero rows, identity Q15 quaternion, synthetic device clock.
    imu = pack("<3BHIBHH", 0xBB, 6, 0x20, 200, 100000, 20, 3800, 0)
    imu += bytes(400) + pack("<4h", 32767, 0, 0, 0) * 20
    imu += b"".join(pack("<IIB", t, t, 3) for t in range(100000, 200000, 5000)) + b"\x55"
    info = pack("<4sI4H4BI", b"R6F2", 2000, 247, 251, 2120, 6, 1, 31, 16, 10, 1) + bytes(24)
    v2 = pack("<BBH", 2, 3, 0x1C) + STA
    v1 = b"\x01\x03" + STA
    query = b"\x01\x0f" + TOKEN
    nack = bytes.fromhex("EE 01 01 FE FF 01 00 55")
    offset = 1700000000000000
    return {
        "usb": {"probe": down(4, bytes(6), b""), "hand_query": down(10, STA, query),
                "hand_reply": up(10, STA, query + v2), "nack_wrap": down(5, STA, nack)},
        "ble": {"read_04": info, "read_09": v1, "read_0A": v2,
                **fragments(0xF2, block), **fragments(0xF3, imu)},
        "wifi": {"announcement": b"EMG_DEVICE_V2|" + STA.hex().upper().encode(),
                 "discovery_reply": b"EMG_HOST_V1", "udp_3333": er,
                 "hand_query": b"XJHC" + TOKEN + STA, "hand_reply": b"XJHC" + TOKEN + v2,
                 "id_query": b"XJHG" + TOKEN + STA, "id_reply": b"XJHG" + TOKEN + v1,
                 "batch_status": b"STAT" + TOKEN + STA + bytes(8),
                 "ptp": pack("<BBBH4q", 221, 1, 67, 65535, 100000, offset, 5000, offset+100000),
                 "ptp_holdover": pack("<BBBH4q", 221, 1, 68, 0, 1100000, offset, 50000, offset+1100000),
                 "imu_group_5": b"IMUB\1\5" + STA,
                 "imu_nack": pack("<BBBHHB", 238, 1, 2, 9, 9, 85),
                 "imu_range": pack("<BBBHHB", 238, 1, 4, 65535, 0, 85)},
        "ble_dongle": {"info_query": down(4, BLE, b"BLEI" + TOKEN),
                       "info_reply": up(4, BLE, b"BLI1" + TOKEN + info),
                       "hand_query": down(14, BLE, TOKEN), "hand_reply": up(14, BLE, TOKEN + v2)},
        "esp_now": {"discovery": b"NBH1\x01\x00\x00\x00",
                    "radio_emg": pack("<4sBBHIH", b"NBR1", 1, 1, 3, 114000, len(er)) + er,
                    "forwarded_emg": up(1, STA, er),
                    "hand_query": down(14, STA, TOKEN), "hand_reply": up(14, STA, TOKEN + v2)},
    }


def vectors():
    return {link: {name: data.hex(" ").upper() for name, data in cases.items()}
            for link, cases in frames().items()}


if __name__ == "__main__":
    expected = json.loads((HERE/"protocol.json").read_text(encoding="utf-8"))
    actual = vectors()
    if expected != actual:
        raise SystemExit("Protocol fixture mismatch. Compare protocol.json with vectors().")
    print(f"Verified {sum(map(len, actual.values()))} frames across {len(actual)} paths")
