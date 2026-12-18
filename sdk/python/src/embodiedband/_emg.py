"""XJ002 EMG decoder for USB, BLE, ER, BP1 and uncompressed v2 frames."""
import struct
import zlib

LEGACY_HEADER = 0xAA
LEGACY_VERSION = 0x02
LEGACY_FOOTER = 0x55
LEGACY_FRAME_BYTES = 64
CHANNELS = 16
STATUS_BYTES = 6
MIN_SAMPLE = -(1 << 23)
MAX_SAMPLE = (1 << 23) - 1
RICE64_MAX_K = 23
RICE64_MAX_ZIGZAG = (16_777_215, 33_554_430, 67_108_860, 134_217_720)
RICE2_TIMESTAMP_VARINT = 0x02
RICE2_STATUS_MASK = 0x0C
RICE2_STATUS_REPEAT = 0x04
RICE2_STATUS_SPARSE = 0x08


class _RiceBitReader:
    """严格读取最低位优先的 Rice 位流。"""

    def __init__(self, data):
        self.data = data
        self.position = 0
        self.cursor = 0
        self.buffer = 0
        self.available = 0

    def _fill(self, count):
        while self.available < count and self.cursor < len(self.data):
            self.buffer |= self.data[self.cursor] << self.available
            self.cursor += 1
            self.available += 8
        if self.available < count:
            raise ValueError("Rice64 一元码缺少终止位")

    def read_bits(self, count):
        if count == 0:
            return 0
        self._fill(count)
        value = self.buffer & ((1 << count) - 1)
        self.buffer >>= count
        self.available -= count
        self.position += count
        return value

    def read_bit(self):
        return self.read_bits(1)

    def read_rice(self, k, maximum):
        quotient = 0
        maximum_quotient = maximum >> k
        while True:
            if not self.available:
                self._fill(1)
            if self.buffer:
                zeros = (self.buffer & -self.buffer).bit_length() - 1
                quotient += zeros
                self.buffer >>= zeros + 1
                self.available -= zeros + 1
                self.position += zeros + 1
                break
            quotient += self.available
            self.position += self.available
            self.available = 0
            if quotient > maximum_quotient:
                raise ValueError("Rice64 一元商超出预测残差边界")
        if quotient > maximum_quotient:
            raise ValueError("Rice64 一元商超出预测残差边界")
        value = (quotient << k) | self.read_bits(k)
        if value > maximum:
            raise ValueError("Rice64 恢复值超出预测残差边界")
        return value


def _signed24(encoded):
    value = int.from_bytes(encoded, "big")
    return value - (1 << 24) if value & (1 << 23) else value


def _build_legacy_frame(seq, timestamp_us, status, channels):
    packet = bytearray(LEGACY_FRAME_BYTES)
    packet[0] = LEGACY_HEADER
    packet[1] = LEGACY_VERSION
    packet[2:4] = seq.to_bytes(2, "little")
    packet[4:8] = timestamp_us.to_bytes(4, "little")
    packet[8] = 2
    for device in range(2):
        block = 9 + device * 27
        packet[block:block + 3] = status[device * 3:device * 3 + 3]
        for channel in range(8):
            value = channels[device * 8 + channel]
            packet[block + 3 + channel * 3:block + 6 + channel * 3] = (
                value & 0xFFFFFF).to_bytes(3, "big")
    packet[-1] = LEGACY_FOOTER
    return bytes(packet)


def _rice_predict(values, index, order):
    if order == 1:
        return values[index - 1]
    if order == 2:
        return 2 * values[index - 1] - values[index - 2]
    return 0


def _rice_unzigzag(value):
    return value // 2 if value & 1 == 0 else -(value // 2) - 1


def _read_uleb128(data, cursor):
    value = 0
    for shift in range(0, 35, 7):
        if cursor >= len(data):
            raise ValueError("Rice2 时间戳 varint 被截断")
        byte = data[cursor]
        cursor += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            if shift and byte == 0:
                raise ValueError("Rice2 时间戳 varint 不是最短形式")
            return value, cursor
    raise ValueError("Rice2 时间戳 varint 超出边界")


def _decode_rice2_timestamps(packet, cursor, count, first, flags):
    timestamps = [first]
    if count == 1:
        return timestamps, cursor
    if not flags & RICE2_TIMESTAMP_VARINT:
        previous = 0
        for _ in range(count - 1):
            if cursor + 2 > len(packet):
                raise ValueError("Rice2 时间戳偏移被截断")
            offset = int.from_bytes(packet[cursor:cursor + 2], "little")
            cursor += 2
            if offset <= previous:
                raise ValueError("Rice2 时间戳偏移未严格递增")
            previous = offset
            timestamps.append((first + offset) & 0xFFFFFFFF)
        return timestamps, cursor
    if cursor + 2 > len(packet):
        raise ValueError("Rice2 时间戳基准被截断")
    base = int.from_bytes(packet[cursor:cursor + 2], "little")
    cursor += 2
    offset = 0
    for _ in range(count - 1):
        encoded, cursor = _read_uleb128(packet, cursor)
        delta = base + _rice_unzigzag(encoded)
        if not 1 <= delta <= 0xFFFF or offset + delta > 0xFFFF:
            raise ValueError("Rice2 时间戳增量超出边界")
        offset += delta
        timestamps.append((first + offset) & 0xFFFFFFFF)
    return timestamps, cursor


def _decode_rice2_statuses(packet, cursor, count, flags):
    mode = flags & RICE2_STATUS_MASK
    if mode == 0:
        end = cursor + count * STATUS_BYTES
        if end > len(packet):
            raise ValueError("Rice2 STATUS 被截断")
        return [packet[offset:offset + STATUS_BYTES]
                for offset in range(cursor, end, STATUS_BYTES)], end
    if mode == RICE2_STATUS_REPEAT:
        if cursor + STATUS_BYTES > len(packet):
            raise ValueError("Rice2 重复 STATUS 被截断")
        status = packet[cursor:cursor + STATUS_BYTES]
        return [status] * count, cursor + STATUS_BYTES
    if mode == RICE2_STATUS_SPARSE:
        bitmap_bytes = (count - 1 + 7) // 8
        if cursor + STATUS_BYTES + bitmap_bytes > len(packet):
            raise ValueError("Rice2 稀疏 STATUS 被截断")
        statuses = [packet[cursor:cursor + STATUS_BYTES]]
        cursor += STATUS_BYTES
        bitmap = packet[cursor:cursor + bitmap_bytes]
        cursor += bitmap_bytes
        if count > 1 and (count - 1) % 8 and bitmap[-1] >> ((count - 1) % 8):
            raise ValueError("Rice2 稀疏 STATUS 填充位非零")
        for index in range(count - 1):
            if bitmap[index // 8] & (1 << (index % 8)):
                if cursor + STATUS_BYTES > len(packet):
                    raise ValueError("Rice2 稀疏 STATUS 变化值被截断")
                statuses.append(packet[cursor:cursor + STATUS_BYTES])
                cursor += STATUS_BYTES
            else:
                statuses.append(statuses[-1])
        return statuses, cursor
    if cursor >= len(packet):
        raise ValueError("Rice2 STATUS 字典数量被截断")
    size = packet[cursor]
    cursor += 1
    if not 1 <= size <= count or cursor + size * STATUS_BYTES > len(packet):
        raise ValueError("Rice2 STATUS 字典无效")
    dictionary = [
        packet[cursor + index * STATUS_BYTES:
               cursor + (index + 1) * STATUS_BYTES]
        for index in range(size)
    ]
    if len(set(dictionary)) != size:
        raise ValueError("Rice2 STATUS 字典包含重复项")
    cursor += size * STATUS_BYTES
    width = (size - 1).bit_length()
    index_bytes = (count * width + 7) // 8
    if cursor + index_bytes > len(packet):
        raise ValueError("Rice2 STATUS 字典索引被截断")
    reader = _RiceBitReader(packet[cursor:cursor + index_bytes])
    indices = [reader.read_bits(width) for _ in range(count)]
    if any(index >= size for index in indices):
        raise ValueError("Rice2 STATUS 字典索引无效")
    remaining = index_bytes * 8 - reader.position
    if any(reader.read_bit() for _ in range(remaining)):
        raise ValueError("Rice2 STATUS 字典填充位非零")
    return [dictionary[index] for index in indices], cursor + index_bytes


def _bp1(data):
    if len(data) < 13:
        raise ValueError("Short BP1 header")
    mode, count, chips, size, seq, stamp = struct.unpack_from("<BBBHHI", data, 2)
    if not 1 <= count <= 44 or chips != 2 or size != len(data) or mode & 127 > 2:
        raise ValueError("Invalid BP1 header")
    times, pos = _decode_rice2_timestamps(data, 13, count, stamp, 0)
    status, pos = _decode_rice2_statuses(data, pos, count, 4 if mode & 128 else 0)
    mode &= 127
    raw = count if mode == 0 else int(mode == 2)
    if len(data) < pos + raw * 48:
        raise ValueError("Truncated BP1 samples")
    rows = [[0] * 16 for _ in times]
    for i in range(raw):
        for j in range(16):
            rows[i][j] = _signed24(data[pos:pos+3])
            pos += 3
    if mode:
        widths = data[pos:pos+16]
        if len(widths) != 16 or max(widths) > 24 + raw:
            raise ValueError("Invalid BP1 column widths")
        pos += 16
        for ch, width in enumerate(widths):
            bits = (count-raw)*width
            end = pos + (bits+7)//8
            reader = _RiceBitReader(data[pos:end])
            for i in range(raw, count):
                value = reader.read_bits(width)
                if width and value >> (width-1):
                    value -= 1 << width
                if raw:
                    value += rows[i-1][ch]
                if not MIN_SAMPLE <= value <= MAX_SAMPLE:
                    raise ValueError("BP1 sample overflow")
                rows[i][ch] = value
            if reader.read_bits(-bits % 8):
                raise ValueError("Nonzero BP1 padding")
            pos = end
    if pos != len(data):
        raise ValueError("Unexpected BP1 tail")
    return [_build_legacy_frame((seq+i) & 65535, t, status[i], rows[i])
            for i, t in enumerate(times)]


def unpack_emg(data):
    if data.startswith(b"\xac\x01"):
        return _bp1(data)
    if data.startswith(b"ER"):
        if not 18 <= len(data) <= 4096:
            raise ValueError("Invalid ER length")
        version, flags, count, channels, size, seq, stamp, crc = struct.unpack_from("<4BHHII", data, 2)
        if (version not in (2, 3) or flags & 240 or not 1 <= count <= 64
                or channels != 16 or size != len(data) or version == 3 and size < 20
                or zlib.crc32(data[:14] + bytes(4) + data[18:]) != crc):
            raise ValueError("Bad ER header or CRC")
        mask = int.from_bytes(data[18:20], "little") if version == 3 else 0
        return _rice(data, 20 if version == 3 else 18, flags, count, seq, stamp, mask)
    if not data.startswith(b"R6F2"):
        if not data or len(data) % 64:
            raise ValueError("Invalid EMG frame size")
        frames = [data[i:i+64] for i in range(0, len(data), 64)]
        if any(f[:2] != b"\xaa\x02" or f[8] != 2 or f[-1] != 85 for f in frames):
            raise ValueError("Invalid EMG v2 header or footer")
        return frames
    if not 18 <= len(data) <= 912:
        raise ValueError("Invalid R6F2 length")
    packet = data[4:-4]
    if zlib.crc32(packet) != int.from_bytes(data[-4:], "little"):
        raise ValueError("R6F2 CRC mismatch")
    flags, count, first_seq, first_timestamp, transform_mask = struct.unpack_from("<BBHIH", packet)
    if count != 16 or flags & 0xE0 or (flags & 0x10 and flags & 0x0C):
        raise ValueError("Invalid R6F2 flags or count")
    return _rice(packet, 10, flags, count, first_seq, first_timestamp, transform_mask)


def _rice(packet, header_bytes, flags, count, first_seq, first_timestamp, transform_mask):
    normal_status = flags & 0x10
    timestamps, cursor = _decode_rice2_timestamps(
        packet, header_bytes, count, first_timestamp, flags)
    if normal_status:
        statuses = [bytes.fromhex("c00000c00000")] * count
    else:
        statuses, cursor = _decode_rice2_statuses(packet, cursor, count, flags)
    rows = [[0] * CHANNELS for _ in range(count)]
    if not flags & 1:
        if len(packet) != cursor + 3 * CHANNELS * count:
            raise ValueError("Rice2 raw 通道长度无效")
        for row in rows:
            for channel in range(CHANNELS):
                row[channel] = _signed24(packet[cursor:cursor + 3])
                cursor += 3
    else:
        if cursor + CHANNELS > len(packet):
            raise ValueError("Rice2 参数表被截断")
        parameters = packet[cursor:cursor + CHANNELS]
        cursor += CHANNELS
        reader = _RiceBitReader(packet[cursor:])
        for channel, parameter in enumerate(parameters):
            if parameter & 0x80:
                raise ValueError("Rice2 参数保留位非零")
            order = parameter >> 5
            k = parameter & 0x1F
            if order > min(2, count - 1) or k > RICE64_MAX_K:
                raise ValueError("Rice2 预测阶数或 k 无效")
            values = []
            for index in range(count):
                maximum = (RICE64_MAX_ZIGZAG[0] if index < order
                           else RICE64_MAX_ZIGZAG[order])
                residual = _rice_unzigzag(reader.read_rice(k, maximum))
                current = (residual if index < order else
                           _rice_predict(values, index, order) + residual)
                if not MIN_SAMPLE <= current <= MAX_SAMPLE:
                    raise ValueError("Rice2 恢复值超出有符号 24-bit 范围")
                values.append(current)
                rows[index][channel] = current
        remaining = len(packet[cursor:]) * 8 - reader.position
        if remaining >= 8:
            raise ValueError("Rice2 块含有未消费的尾随数据")
        if any(reader.read_bit() for _ in range(remaining)):
            raise ValueError("Rice2 位流填充位非零")
        cursor = len(packet)
    if cursor != len(packet):
        raise ValueError("Rice2 块含有尾随数据")
    if transform_mask:
        previous = [0] * CHANNELS
        for row in rows:
            previous_error = 0
            for channel in range(CHANNELS):
                prediction = (3 * previous[channel] + 2) // 4
                if transform_mask & (1 << channel):
                    error = _wrap_signed24(row[channel] + previous_error)
                    row[channel] = _wrap_signed24(error + prediction)
                else:
                    error = _wrap_signed24(row[channel] - prediction)
                previous_error = error
            previous = row
    return [
        _build_legacy_frame(
            (first_seq + index) & 0xFFFF,
            timestamps[index], statuses[index], rows[index])
        for index in range(count)
    ]


def _wrap_signed24(value):
    """在 24-bit 二补码环内恢复时空预测，覆盖正负满量程边界。"""
    value &= 0xFFFFFF
    return value - 0x1000000 if value & 0x800000 else value
