/** @file codec.c
 * @brief 解码肌电和IMU。整包检查通过后，才把样本复制给调用方。
 */
#include "internal.h"
#include <limits.h>

uint32_t wrist_crc32(const uint8_t *p, size_t n) {
  uint32_t crc = 0xffffffffU;
  for (size_t i = 0; i < n; i++) {
    crc ^= p[i];
    for (unsigned b = 0; b < 8; b++)
      crc = (crc >> 1) ^ (0xedb88320U & (0U - (crc & 1U)));
  }
  return ~crc;
}
typedef struct {
  const uint8_t *p;
  size_t size, bit;
  int ok;
} bits;
static uint32_t get(bits *r, unsigned n) {
  uint32_t v = 0;
  if (n > 32 || r->bit > r->size || n > r->size - r->bit) {
    r->ok = 0;
    return 0;
  }
  for (unsigned i = 0; i < n; i++, r->bit++)
    v |= (uint32_t)((r->p[r->bit / 8] >> (r->bit % 8)) & 1U) << i;
  return v;
}
static int64_t zig(uint32_t x) {
  return x & 1U ? -(int64_t)(x / 2) - 1 : (int64_t)(x / 2);
}
static int sign_read(bits *r, unsigned width, int32_t *v) {
  if (width > 25)
    return 0;
  uint32_t u = get(r, width);
  *v = width && (u & (1U << (width - 1)))
           ? (int32_t)((int64_t)u - (1LL << width))
           : (int32_t)u;
  return r->ok;
}
static int padding(bits *r) {
  size_t left = r->bit <= r->size ? r->size - r->bit : 8;
  return r->ok && left < 8 && get(r, (unsigned)left) == 0;
}
static int varint(const uint8_t *p, size_t n, size_t *pos, uint32_t *out) {
  uint32_t v = 0;
  for (unsigned i = 0; i < 5; i++) {
    if (*pos >= n)
      return 0;
    unsigned b = p[(*pos)++];
    if (i == 4 && b >= 16)
      return 0;
    v |= (uint32_t)(b & 127) << (7 * i);
    if (!(b & 128)) {
      if (i && !b)
        return 0;
      *out = v;
      return 1;
    }
  }
  return 0;
}
static int range24(int64_t x) { return x >= -8388608 && x <= 8388607; }
static int32_t wrap24(int64_t x) {
  uint32_t v = (uint32_t)((uint64_t)x & 0xffffff);
  return v & 0x800000 ? (int32_t)v - 16777216 : (int32_t)v;
}
static int64_t floor4(int64_t x) { return x >= 0 ? x / 4 : -((-x + 3) / 4); }
static int statuses(const uint8_t *p, size_t len, size_t *cursor, unsigned n,
                    unsigned flags, wrist_emg *rows) {
  size_t c = *cursor;
  unsigned mode = flags & 12;
  if (mode == 0) {
    if (c + 6 * n > len)
      return 0;
    for (unsigned i = 0; i < n; i++)
      memcpy(rows[i].status, p + c + 6 * i, 6);
    c += 6 * n;
  } else if (mode == 4) {
    if (c + 6 > len)
      return 0;
    for (unsigned i = 0; i < n; i++)
      memcpy(rows[i].status, p + c, 6);
    c += 6;
  } else if (mode == 8) {
    unsigned bytes = (n - 1 + 7) / 8;
    if (c + 6 + bytes > len)
      return 0;
    memcpy(rows[0].status, p + c, 6);
    c += 6;
    const uint8_t *map = p + c;
    c += bytes;
    if (bytes && (n - 1) % 8 && map[bytes - 1] >> ((n - 1) % 8))
      return 0;
    for (unsigned i = 1; i < n; i++) {
      if (map[(i - 1) / 8] & (1U << ((i - 1) % 8))) {
        if (c + 6 > len)
          return 0;
        memcpy(rows[i].status, p + c, 6);
        c += 6;
      } else
        memcpy(rows[i].status, rows[i - 1].status, 6);
    }
  } else {
    if (c >= len)
      return 0;
    unsigned d = p[c++], w = 0;
    if (!d || d > n || c + 6 * d > len)
      return 0;
    const uint8_t *dict = p + c;
    c += 6 * d;
    for (unsigned i = 0; i < d; i++)
      for (unsigned j = 0; j < i; j++)
        if (!memcmp(dict + 6 * i, dict + 6 * j, 6))
          return 0;
    for (unsigned v = d - 1; v; v >>= 1)
      w++;
    size_t bytes = (n * w + 7) / 8;
    if (c + bytes > len)
      return 0;
    bits r = {p + c, bytes * 8, 0, 1};
    for (unsigned i = 0; i < n; i++) {
      unsigned k = get(&r, w);
      if (k >= d)
        return 0;
      memcpy(rows[i].status, dict + 6 * k, 6);
    }
    if (!padding(&r))
      return 0;
    c += bytes;
  }
  *cursor = c;
  return 1;
}
static int rice_decode(const uint8_t *p, size_t len, int compact,
                       wrist_emg *rows, size_t *count) {
  unsigned n, flags, mask = 0;
  size_t c;
  uint16_t seq;
  uint32_t first;
  if (compact) {
    if (len < 10 || len > 904 || p[1] != 16)
      return 0;
    flags = p[0];
    n = p[1];
    seq = (uint16_t)rd(p + 2, 2);
    first = rd(p + 4, 4);
    mask = rd(p + 8, 2);
    c = 10;
  } else {
    if (len < 18 || len > 4096 || p[0] != 'E' || p[1] != 'R' ||
        (p[2] != 2 && p[2] != 3))
      return 0;
    c = p[2] == 3 ? 20 : 18;
    if (len < c || rd(p + 6, 2) != len || p[5] != 16)
      return 0;
    uint8_t check[4096];
    memcpy(check, p, len);
    memset(check + 14, 0, 4);
    if (wrist_crc32(check, len) != rd(p + 14, 4))
      return 0;
    flags = p[3];
    n = p[4];
    seq = (uint16_t)rd(p + 8, 2);
    first = rd(p + 10, 4);
    if (p[2] == 3)
      mask = rd(p + 18, 2);
  }
  if (!n || n > 64 || flags & (compact ? 224U : 240U) ||
      ((flags & 16) && (flags & 12)))
    return 0;
  rows[0].device_us = first;
  uint32_t offset = 0;
  if (n > 1 && (flags & 2)) {
    if (c + 2 > len)
      return 0;
    unsigned base = rd(p + c, 2);
    c += 2;
    for (unsigned i = 1; i < n; i++) {
      uint32_t code;
      if (!varint(p, len, &c, &code))
        return 0;
      int64_t step = (int64_t)base + zig(code);
      if (step < 1 || step > 65535 || offset + (uint32_t)step > 65535)
        return 0;
      offset += (uint32_t)step;
      rows[i].device_us = first + offset;
    }
  } else
    for (unsigned i = 1; i < n; i++) {
      if (c + 2 > len)
        return 0;
      uint32_t off = rd(p + c, 2);
      c += 2;
      if (off <= offset)
        return 0;
      offset = off;
      rows[i].device_us = first + off;
    }
  for (unsigned i = 0; i < n; i++)
    rows[i].seq = (uint16_t)(seq + i);
  if (compact && (flags & 16)) {
    for (unsigned i = 0; i < n; i++)
      memcpy(rows[i].status, "\xc0\0\0\xc0\0\0", 6);
  } else if (!statuses(p, len, &c, n, flags, rows))
    return 0;
  if (!(flags & 1)) {
    if (c + 48 * n != len)
      return 0;
    for (unsigned i = 0; i < n; i++)
      for (unsigned ch = 0; ch < 16; ch++) {
        rows[i].counts[ch] = s24(p + c);
        c += 3;
      }
  } else {
    if (c + 16 > len)
      return 0;
    const uint8_t *parameters = p + c;
    c += 16;
    bits r = {p + c, (len - c) * 8, 0, 1};
    for (unsigned ch = 0; ch < 16; ch++) {
      unsigned order = parameters[ch] >> 5, k = parameters[ch] & 31;
      if (order > 2 || order >= n || k > 23)
        return 0;
      for (unsigned i = 0; i < n; i++) {
        uint32_t maximum =
            (i < order) ? 16777215U
                        : (uint32_t[]){16777215U, 33554430U, 67108860U}[order];
        uint32_t q = 0;
        while (r.ok && get(&r, 1) == 0) {
          if (++q > (maximum >> k))
            return 0;
        }
        uint32_t code = (q << k) | get(&r, k);
        if (!r.ok || code > maximum)
          return 0;
        int64_t value = zig(code);
        if (i >= order && order)
          value += order == 1
                       ? rows[i - 1].counts[ch]
                       : 2LL * rows[i - 1].counts[ch] - rows[i - 2].counts[ch];
        if (!range24(value))
          return 0;
        rows[i].counts[ch] = (int32_t)value;
      }
    }
    if (!padding(&r))
      return 0;
    c = len;
  }
  if (c != len)
    return 0;
  if (compact || p[2] == 3) {
    int32_t previous[16] = {0};
    for (unsigned i = 0; i < n; i++) {
      int32_t left = 0;
      for (unsigned ch = 0; ch < 16; ch++) {
        int64_t prediction = floor4(3LL * previous[ch] + 2);
        int32_t error;
        if (mask & (1U << ch)) {
          error = wrap24((int64_t)rows[i].counts[ch] + left);
          rows[i].counts[ch] = wrap24(error + prediction);
        } else
          error = wrap24(rows[i].counts[ch] - prediction);
        left = error;
        previous[ch] = rows[i].counts[ch];
      }
    }
  }
  *count = n;
  return 1;
}
static int bp_decode(const uint8_t *p, size_t len, wrist_emg *rows,
                     size_t *count) {
  if (len < 13 || p[0] != 0xac || p[1] != 1 || p[4] != 2 || rd(p + 5, 2) != len)
    return 0;
  unsigned n = p[3], mode = p[2] & 127, repeat = p[2] & 128;
  if (!n || n > 44 || mode > 2)
    return 0;
  size_t c = 13;
  uint32_t first = rd(p + 9, 4), off = 0;
  for (unsigned i = 0; i < n; i++) {
    rows[i].seq = (uint16_t)(rd(p + 7, 2) + i);
    if (i) {
      if (c + 2 > len)
        return 0;
      uint32_t next = rd(p + c, 2);
      c += 2;
      if (next <= off)
        return 0;
      off = next;
    }
    rows[i].device_us = first + off;
  }
  if (c + 6 * (repeat ? 1 : n) > len)
    return 0;
  for (unsigned i = 0; i < n; i++)
    memcpy(rows[i].status, p + c + 6 * (repeat ? 0 : i), 6);
  c += 6 * (repeat ? 1 : n);
  if (!mode) {
    if (c + 48 * n != len)
      return 0;
    for (unsigned i = 0; i < n; i++)
      for (unsigned ch = 0; ch < 16; ch++) {
        rows[i].counts[ch] = s24(p + c);
        c += 3;
      }
  } else {
    if (mode == 2) {
      if (c + 48 > len)
        return 0;
      for (unsigned ch = 0; ch < 16; ch++) {
        rows[0].counts[ch] = s24(p + c);
        c += 3;
      }
    }
    if (c + 16 > len)
      return 0;
    const uint8_t *widths = p + c;
    c += 16;
    for (unsigned ch = 0; ch < 16; ch++) {
      unsigned w = widths[ch];
      if (w > (mode == 1 ? 24 : 25))
        return 0;
      unsigned number = n - (mode == 2);
      size_t bytes = ((size_t)number * w + 7) / 8;
      if (c + bytes > len)
        return 0;
      bits r = {p + c, bytes * 8, 0, 1};
      for (unsigned i = mode == 2; i < n; i++) {
        int32_t v;
        if (!sign_read(&r, w, &v))
          return 0;
        int64_t value = v;
        if (mode == 2)
          value += rows[i - 1].counts[ch];
        if (!range24(value))
          return 0;
        rows[i].counts[ch] = (int32_t)value;
      }
      if (!padding(&r))
        return 0;
      c += bytes;
    }
  }
  if (c != len)
    return 0;
  *count = n;
  return 1;
}
int wrist_decode_emg(const uint8_t *p, size_t len, int compact, wrist_emg *out,
                     size_t cap, size_t *count) {
  if (count)
    *count = 0;
  if (!p || !out || !count || !len || len > 4096)
    return WRIST_INVALID;
  wrist_emg rows[64];
  memset(rows, 0, sizeof(rows));
  size_t n = 0;
  int ok = 0;
  if (compact)
    ok = rice_decode(p, len, 1, rows, &n);
  else if (len >= 4 && !memcmp(p, "R6F2", 4)) {
    if (len < 18 || len > 912 ||
        wrist_crc32(p + 4, len - 8) != rd(p + len - 4, 4))
      return WRIST_INVALID;
    ok = rice_decode(p + 4, len - 8, 1, rows, &n);
  } else if (len >= 2 && !memcmp(p, "ER", 2))
    ok = rice_decode(p, len, 0, rows, &n);
  else if (p[0] == 0xac)
    ok = bp_decode(p, len, rows, &n);
  else if (len % 64 == 0 && len / 64 <= 22) {
    n = len / 64;
    ok = 1;
    for (size_t i = 0; i < n; i++) {
      const uint8_t *f = p + 64 * i;
      if (f[0] != 0xaa || f[1] != 2 || f[8] != 2 || f[63] != 0x55) {
        ok = 0;
        break;
      }
      rows[i].seq = (uint16_t)rd(f + 2, 2);
      rows[i].device_us = rd(f + 4, 4);
      memcpy(rows[i].status, f + 9, 3);
      memcpy(rows[i].status + 3, f + 36, 3);
      for (unsigned ch = 0; ch < 16; ch++)
        rows[i].counts[ch] = s24(f + 12 + (ch / 8) * 27 + (ch % 8) * 3);
    }
  }
  if (!ok)
    return WRIST_INVALID;
  if (n > cap)
    return WRIST_CAPACITY;
  memcpy(out, rows, n * sizeof(*out));
  *count = n;
  return WRIST_OK;
}
int wrist_decode_imu(const uint8_t *p, size_t len, wrist_imu *out, size_t cap,
                     size_t *count) {
  if (count)
    *count = 0;
  if (!p || !out || !count || len < 15 || len > 909)
    return WRIST_INVALID;
  uint8_t restored[909];
  if (p[1] >= 8 && p[1] <= 11) {
    len = wrist_imu_restore(p, len, restored, sizeof(restored));
    if (!len)
      return WRIST_INVALID;
    p = restored;
  }
  unsigned h = p[1] == 6 ? 14 : p[1] == 7 ? 20 : 0, n = p[9];
  /* USB v6/v7 can pad each of the three arrays to ten slots. */
  unsigned slots = n < 10 && len == h + 37 * 10 + 1 ? 10 : n;
  if (!h || !n || n > 24 || len != h + 37 * slots + 1 || p[0] != 0xbb ||
      p[2] != 0x20 || p[len - 1] != 0x55)
    return WRIST_INVALID;
  if (n > cap)
    return WRIST_CAPACITY;
  wrist_imu rows[24];
  memset(rows, 0, sizeof(rows));
  for (unsigned i = 0; i < n; i++) {
    wrist_imu *r = rows + i;
    r->packet_seq = (uint16_t)rd(p + 3, 2);
    r->index = (uint8_t)i;
    r->device_us = rd(p + h + 28 * slots + 9 * i, 4);
    r->mag_device_us = rd(p + h + 28 * slots + 9 * i + 4, 4);
    r->time_flags = p[h + 28 * slots + 9 * i + 8];
    if ((r->time_flags & 192) || (r->time_flags & 9) == 9 ||
        (r->time_flags & 18) == 18 || (i == 0 && r->device_us != rd(p + 5, 4)))
      return WRIST_INVALID;
    for (unsigned ch = 0; ch < 9; ch++)
      r->axes[ch] = s16(p + h + 20 * i + 2 * ch);
    for (unsigned ch = 0; ch < 4; ch++)
      r->q15[ch] = s16(p + h + 20 * slots + 8 * i + 2 * ch);
    r->heading_unc_deg = p[h + 20 * i + 18];
    r->mag_gain8 = p[h + 20 * i + 19];
    r->battery_length = (uint8_t)(h - 10);
    memcpy(r->battery, p + 10, h - 10);
  }
  memcpy(out, rows, n * sizeof(*out));
  *count = n;
  return WRIST_OK;
}
