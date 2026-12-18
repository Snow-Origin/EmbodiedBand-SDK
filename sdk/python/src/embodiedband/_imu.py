"""XJ002 IMU v8-v11 grouped decoder."""
import struct
import zlib


class _ImuBits:
    """读取最多909字节包内的LSB位流，截断和残差超界均拒绝。"""
    def __init__(self, data):
        self.value, self.size, self.position = int.from_bytes(data, 'little'), len(data) * 8, 0

    def bits(self, count):
        if not 0 <= count <= 24 or self.position + count > self.size:
            raise ValueError('IMU truncated bits')
        value = (self.value >> self.position) & ((1 << count) - 1)
        self.position += count
        return value

    def signed(self, width):
        value = self.bits(width)
        return value - (1 << width) if value & (1 << (width - 1)) else value

    def rice(self, k):
        quotient = 0
        while not self.bits(1):
            quotient += 1
            if quotient > (262140 >> k):
                raise ValueError('IMU residual overflow')
        value = (quotient << k) | self.bits(k)
        if value > 262140:
            raise ValueError('IMU residual overflow')
        return value // 2 if not value & 1 else -(value // 2) - 1


def _decode_imu_times(data, count):
    """有界恢复两列uint32模时间与标志，拒绝非规范varint及游程。"""
    position = 0
    def read(size):
        nonlocal position
        if position + size > len(data):
            raise ValueError('IMU truncated time block')
        value = data[position:position+size]
        position += size
        return value
    def varint():
        value = 0
        for i in range(5):
            byte = read(1)[0]
            if i == 4 and byte >= 16:
                raise ValueError('IMU time varint overflow')
            value |= (byte & 127) << (7*i)
            if byte < 128:
                if i and byte == 0:
                    raise ValueError('IMU noncanonical time varint')
                return value
        raise ValueError('IMU invalid time varint')
    control = read(1)[0]
    if control & 192:
        raise ValueError('IMU reserved time control')
    columns = []
    for channel in (0,1):
        mode = (control >> (2*channel)) & 3
        if mode == 3 or mode == 2 and count < 2:
            raise ValueError('IMU invalid time prediction')
        values, step = [], 0
        for i in range(count):
            if mode == 0 or i == 0 or mode == 2 and i == 1:
                value = int.from_bytes(read(4),'little')
                if mode == 2 and i == 1:
                    step, value = value, (values[-1]+value)&0xffffffff
            else:
                code = varint()
                step = code if mode == 1 else (step + ((code>>1) ^ -(code&1)))&0xffffffff
                value = (values[-1]+step)&0xffffffff
            values.append(value)
        columns.append(values)
    mode, flags = (control >> 4)&3, []
    if mode == 3:
        raise ValueError('IMU invalid time flag mode')
    while len(flags) < count:
        run = read(1)[0] if mode == 2 else count if mode == 1 else 1
        if not 1 <= run <= count-len(flags):
            raise ValueError('IMU invalid time flag run')
        flags.extend([read(1)[0]]*run)
    if position != len(data):
        raise ValueError('IMU trailing time bytes')
    return b''.join(struct.pack('<IIB',a,b,f) for a,b,f in zip(*columns,flags))


def _wire_size(prefix):
    """Check the declared length of a compressed v8–v11 packet."""
    version = prefix[1]
    header = 20 if version & 1 else 14
    if len(prefix) < header + 2:
        return None
    count = prefix[9]
    size = header + 7 + int.from_bytes(prefix[header:header + 2], 'little')
    if (prefix[2] != 0x20 or not 1 <= count <= 24
            or not header + 8 + (9*count if version < 10 else 0) <= size < header + 37 * count + 1):
        raise ValueError('IMU invalid compressed length/count')
    return size


def unpack_imu(data, *, fixed_slots=False):
    """验证v8～v11并逐字节恢复原始v6/v7；旧格式留给原解析器校验。

    Args:
        data: 一个完整压缩或旧IMU包。
        fixed_slots: N≤10补成十槽，N>10保留N槽；补槽不计为样本。
    Returns:
        保留原始整数及全部头字段的v6/v7字节，或未经修改的旧包。
    Raises:
        ValueError: 压缩头、CRC、参数、原值范围、适配列或填充无效。
    """
    if len(data) < 2 or data[1] not in (8, 9, 10, 11):
        return bytes(data)
    size = _wire_size(data)
    if size is None or len(data) != size or data[-5] != 0x55:
        raise ValueError('IMU invalid compressed frame')
    if zlib.crc32(data[:-4]) != int.from_bytes(data[-4:], 'little'):
        raise ValueError('IMU CRC mismatch')
    header, count = (20 if data[1] & 1 else 14), data[9]
    if data[1] >= 10:
        group_size = int.from_bytes(data[header+2:header+4],'little')
        payload = data[header+4:header+4+group_size]
        if not group_size or header+4+group_size > len(data)-5:
            raise ValueError('IMU invalid numeric length')
        times = _decode_imu_times(data[header+4+group_size:-5],count)
    else:
        payload, times = data[header+2:-5-9*count], data[-5-9*count:-5]
    if int.from_bytes(times[:4], 'little') != int.from_bytes(data[5:9], 'little'):
        raise ValueError('IMU timing first timestamp mismatch')
    for i in range(count):
        flags = times[9*i+8]
        if flags & 0xc0 or flags & 9 == 9 or flags & 18 == 18:
            raise ValueError('IMU timing flags invalid')
    if len(payload) < (2 if count>15 else 1):
        raise ValueError('IMU truncated grouped control')
    control = payload[0]
    if (control & 15 != (0 if count > 15 else count)
            or count > 15 and (len(payload)<2 or payload[1]!=count)
            or control & 16 and control & 240 != 16):
        raise ValueError('IMU invalid grouped control')
    mode, compact = (control >> 5) & 3, bool(control & 128)
    reader = _ImuBits(payload[2 if count > 15 else 1:])
    extension = mode == 3
    if extension:
        mode = reader.bits(2)
        if mode == 3:
            raise ValueError('IMU invalid seed mode')
    if control & 16:
        plans, widths, group_log = [(3, 0)] * 16, [], 0
    else:
        low, span = (reader.bits(5), reader.bits(3)) if compact else (0, 0)
        if low > 24 or span > 5:
            raise ValueError('IMU invalid shared k')
        plans = []
        for _ in range(16):
            constant = False
            if compact:
                order = reader.bits(2)
                k = low + reader.bits(span) if order != 3 else 0
                if extension and order == 3:
                    tag = reader.bits(3)
                    if tag > 1:
                        raise ValueError('IMU unsupported escape')
                    if tag:
                        order, k, constant = 1, 25, True
            else:
                parameter = reader.bits(7)
                order, k = parameter >> 5, parameter & 31
                if extension and parameter == 126:
                    order, k, constant = 1, 25, True
            if (order == 3 and k != (0 if compact else 31)
                    or order != 3 and (order > count or k > (25 if constant else 24))):
                raise ValueError('IMU invalid column plan')
            plans.append((order, k))
        group_log = reader.bits(3) if mode == 2 else 0
        if group_log > 4:
            raise ValueError('IMU invalid seed group')
        widths = [reader.bits(5) + 1 for _ in range(16 >> group_log)] if mode == 2 else []
        if any(w > 24 for w in widths):
            raise ValueError('IMU invalid shared width')
    columns = []
    for channel, (order, k) in enumerate(plans):
        width = (24 if order == 3 else widths[channel >> group_log] if mode == 2 else
                 reader.bits(5) + 1 if mode == 1 and order in (1, 2) else 24)
        if width > 24:
            raise ValueError('IMU invalid width')
        seeds = count if order == 3 else 1 if k == 25 or mode == 2 and order else order
        values = [reader.signed(width) for _ in range(seeds)]
        if k == 25:
            values *= count
        elif order != 3:
            for i in range(seeds, count):
                prediction = 0 if not order else values[-1] if order == 1 or i == 1 else 2 * values[-1] - values[-2]
                values.append(prediction + reader.rice(k))
        lo, hi = (0, 255) if channel in (9, 10) else (-32768, 32767)
        if any(not lo <= v <= hi for v in values) or channel == 15 and any(values):
            raise ValueError('IMU restored value/adapter overflow')
        columns.append(values)
    remaining = reader.size - reader.position
    if remaining >= 8 or reader.bits(remaining):
        raise ValueError('IMU trailing bytes/padding')
    prefix = bytearray(data[:header])
    prefix[1] = 6 + (data[1]&1)
    rows = list(zip(*columns[:15]))
    axes = b''.join(struct.pack('<9hBB', *row[:11]) for row in rows)
    quats = b''.join(struct.pack('<4h', *row[11:]) for row in rows)
    if fixed_slots:
        axes += bytes(max(0,10 - count) * 20)
        quats += bytes(max(0,10 - count) * 8)
        times += bytes(max(0,10-count)*9)
    return bytes(prefix) + axes + quats + times + b'\x55'
