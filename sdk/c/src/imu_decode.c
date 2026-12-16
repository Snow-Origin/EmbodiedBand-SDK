/** @file imu_decode.c
 * @brief 将IMU v8–v11压缩包还原成v6/v7数据。使用SDK的CRC校验，失败时不改调用方的输出数组。
 */
#include "internal.h"
#include <stdbool.h>
#include <string.h>
#define MAX_PACKET 909U
#define CHANNELS 16U
#define MAX_SAMPLES 24U
typedef struct {
  const uint8_t *data;
  size_t bit, size;
  bool ok;
} reader_t;
static uint32_t le(const uint8_t *p, unsigned bytes) {
  uint32_t value = 0;
  for (unsigned i = 0; i < bytes; ++i)
    value |= (uint32_t)p[i] << (8U * i);
  return value;
}

static void put_le(uint8_t *p, uint32_t value, unsigned bytes) {
  for (unsigned i = 0; i < bytes; ++i)
    p[i] = (uint8_t)(value >> (8U * i));
}

static size_t value_offset(unsigned header, unsigned count, unsigned channel,
                           unsigned i) {
  return channel < 9    ? header + i * 20U + channel * 2U
         : channel < 11 ? header + i * 20U + 18U + channel - 9U
                        : header + count * 20U + i * 8U + (channel - 11U) * 2U;
}

static uint32_t take(reader_t *r, unsigned count) {
  if (count > 24 || r->bit > r->size || count > r->size - r->bit) {
    r->ok = false;
    return 0;
  }
  uint32_t value = 0;
  for (unsigned i = 0; i < count; ++i, ++r->bit)
    value |= (uint32_t)((r->data[r->bit / 8U] >> (r->bit % 8U)) & 1U) << i;
  return value;
}

static int32_t signed_bits(reader_t *r, unsigned count) {
  uint32_t value = take(r, count);
  return value & (1U << (count - 1U)) ? (int32_t)value - (int32_t)(1U << count)
                                      : (int32_t)value;
}

static int32_t residual(reader_t *r, unsigned k) {
  uint32_t q = 0;
  while (r->ok && !take(r, 1)) {
    if (++q > (262140U >> k)) {
      r->ok = false;
      return 0;
    }
  }
  uint32_t value = (q << k) | take(r, k);
  if (value > 262140U)
    r->ok = false;
  return value & 1U ? -(int32_t)(value / 2U) - 1 : (int32_t)(value / 2U);
}

static bool times_valid(const uint8_t *times, const uint8_t *header,
                        unsigned count) {
  if (le(times, 4) != le(header + 5, 4))
    return false;
  for (unsigned i = 0; i < count; ++i) {
    unsigned f = times[9U * i + 8U];
    if ((f & 0xc0U) || (f & 9U) == 9U || (f & 18U) == 18U)
      return false;
  }
  return true;
}

static bool time_take_varint(const uint8_t **cursor, const uint8_t *end,
                             uint32_t *value) {
  uint32_t result = 0;
  for (unsigned i = 0; i < 5; ++i) {
    if (*cursor == end)
      return false;
    unsigned byte = *(*cursor)++;
    if (i == 4 && byte >= 16)
      return false;
    result |= (uint32_t)(byte & 127U) << (7U * i);
    if (!(byte & 128U)) {
      if (i && !byte)
        return false;
      *value = result;
      return true;
    }
  }
  return false;
}

static bool time_decode(const uint8_t *input, size_t size, unsigned n,
                        uint8_t *times) {
  if (!size || (input[0] & 192U))
    return false;
  unsigned control = input[0];
  const uint8_t *cursor = input + 1, *end = input + size;
  for (unsigned c = 0; c < 2; ++c) {
    unsigned mode = (control >> (2U * c)) & 3U;
    if (mode == 3 || (mode == 2 && n < 2))
      return false;
    uint32_t previous = 0, step = 0;
    for (unsigned i = 0; i < n; ++i) {
      uint32_t value;
      if (!mode || !i || (mode == 2 && i == 1)) {
        if ((size_t)(end - cursor) < 4)
          return false;
        value = le(cursor, 4);
        cursor += 4;
        if (mode == 2 && i == 1) {
          step = value;
          value += previous;
        }
      } else {
        uint32_t code;
        if (!time_take_varint(&cursor, end, &code))
          return false;
        step = mode == 1 ? code : step + ((code >> 1) ^ (0U - (code & 1U)));
        value = previous + step;
      }
      put_le(times + 9U * i + 4U * c, value, 4);
      previous = value;
    }
  }
  unsigned mode = (control >> 4) & 3U;
  if (mode == 3)
    return false;
  for (unsigned i = 0; i < n;) {
    unsigned run = 1, flag;
    if (cursor == end)
      return false;
    if (mode == 2) {
      run = *cursor++;
      if (!run || run > n - i || cursor == end)
        return false;
    }
    if (mode == 1)
      run = n;
    flag = *cursor++;
    while (run--)
      times[9U * i++ + 8U] = (uint8_t)flag;
  }
  return cursor == end;
}

size_t wrist_imu_restore(const uint8_t *input, size_t length, uint8_t *output,
                         size_t capacity) {
  if (!input || !output || length < 22 || length > MAX_PACKET ||
      input[0] != 0xbb || input[2] != 0x20)
    return 0;
  unsigned h = input[1] == 8 || input[1] == 10   ? 14
               : input[1] == 9 || input[1] == 11 ? 20
                                                 : 0,
           n = input[9];
  size_t raw_size = h + 37U * n + 1U;
  if (!h || !n || n > MAX_SAMPLES || length < h + 8U || length >= raw_size ||
      capacity < raw_size || length != h + 7U + le(input + h, 2) ||
      input[length - 5] != 0x55 ||
      wrist_crc32(input, length - 4) != le(input + length - 4, 4))
    return 0;
  bool timed = input[1] >= 10;
  size_t payload_size = length - h - 7U, group_size;
  const uint8_t *payload = input + h + 2;
  uint8_t packet[MAX_PACKET] = {0};
  memcpy(packet, input, h);
  packet[1] = (uint8_t)(6U + (input[1] & 1U));
  packet[raw_size - 1] = 0x55;
  uint8_t *times = packet + h + 28U * n;
  if (timed) {
    if (payload_size < 3)
      return 0;
    group_size = le(payload, 2);
    payload += 2;
    if (!group_size || group_size > payload_size - 2U ||
        !time_decode(payload + group_size, payload_size - 2U - group_size, n,
                     times))
      return 0;
  } else {
    if (payload_size <= 9U * n)
      return 0;
    group_size = payload_size - 9U * n;
    memcpy(times, payload + group_size, 9U * n);
  }
  if (!times_valid(times, input, n))
    return 0;
  uint8_t control = payload[0];
  unsigned control_bytes = n > 15 ? 2U : 1U;
  if (group_size < control_bytes || (control & 15U) != (n > 15 ? 0U : n) ||
      (n > 15 && payload[1] != n) ||
      ((control & 16U) && (control & 240U) != 16U))
    return 0;
  unsigned mode = (control >> 5) & 3U;
  bool compact = control & 128U, extension = mode == 3;
  reader_t r = {payload + control_bytes, 0, (group_size - control_bytes) * 8U,
                true};
  if (extension) {
    mode = take(&r, 2);
    if (mode == 3)
      return 0;
  }
  uint8_t orders[CHANNELS] = {0}, ks[CHANNELS] = {0}, widths[CHANNELS] = {0};
  unsigned group_log = 0;
  if (control & 16U)
    memset(orders, 3, sizeof(orders));
  else {
    unsigned low = compact ? take(&r, 5) : 0, span = compact ? take(&r, 3) : 0;
    if (!r.ok || low > 24 || span > 5)
      return 0;
    for (unsigned c = 0; c < CHANNELS; ++c) {
      unsigned order, k;
      bool constant = false;
      if (compact) {
        order = take(&r, 2);
        k = order != 3 ? low + take(&r, span) : 0;
        if (extension && order == 3) {
          unsigned tag = take(&r, 3);
          if (tag > 1)
            return 0;
          if (tag) {
            order = 1;
            k = 25;
            constant = true;
          }
        }
      } else {
        unsigned p = take(&r, 7);
        order = p >> 5;
        k = p & 31U;
        if (extension && p == 126) {
          order = 1;
          k = 25;
          constant = true;
        }
      }
      if (!r.ok || (order == 3 && k != (compact ? 0U : 31U)) ||
          (order != 3 && (order > n || k > (constant ? 25U : 24U))))
        return 0;
      orders[c] = (uint8_t)order;
      ks[c] = (uint8_t)k;
    }
    group_log = mode == 2 ? take(&r, 3) : 0;
    if (group_log > 4)
      return 0;
    if (mode == 2)
      for (unsigned c = 0; c < (16U >> group_log); ++c) {
        widths[c] = (uint8_t)(take(&r, 5) + 1U);
        if (widths[c] > 24)
          return 0;
      }
  }
  for (unsigned c = 0; c < CHANNELS; ++c) {
    unsigned order = orders[c], k = ks[c];
    unsigned sw = order == 3           ? 24
                  : mode == 2          ? widths[c >> group_log]
                  : mode == 1 && order ? take(&r, 5) + 1U
                                       : 24;
    if (!r.ok || !sw || sw > 24)
      return 0;
    unsigned seeds = order == 3                        ? n
                     : k == 25 || (mode == 2 && order) ? 1
                                                       : order;
    int32_t previous = 0, before = 0;
    for (unsigned i = 0; i < n; ++i) {
      int32_t value;
      if (k == 25 && i)
        value = previous;
      else if (i < seeds)
        value = signed_bits(&r, sw);
      else {
        int32_t predict = !order                 ? 0
                          : order == 1 || i == 1 ? previous
                                                 : 2 * previous - before;
        value = predict + residual(&r, k);
      }
      if (!r.ok ||
          ((c == 9 || c == 10) ? (value < 0 || value > 255)
                               : (value < -32768 || value > 32767)) ||
          (c == 15 && value))
        return 0;
      if (c < 15)
        put_le(packet + value_offset(h, n, c, i), (uint32_t)value,
               c == 9 || c == 10 ? 1 : 2);
      before = previous;
      previous = value;
    }
  }
  if (!r.ok || r.bit > r.size || r.size - r.bit >= 8 ||
      take(&r, (unsigned)(r.size - r.bit)))
    return 0;
  memcpy(output, packet, raw_size);
  return raw_size;
}
