/** @file session.c
 * @brief 保存一只腕带的USB/BLE分包、重复数据和对时记录。连接、设备地址、左右手和时钟由应用提供。
 */
#include "internal.h"
#include <limits.h>

static int mac_ok(const uint8_t *mac) {
  static const uint8_t zero[6] = {0};
  return mac && !(mac[0] & 1) && memcmp(mac, zero, 6);
}
static int64_t i64(const uint8_t *p) {
  uint64_t u = 0;
  for (unsigned i = 0; i < 8; i++)
    u |= (uint64_t)p[i] << (8 * i);
  return u <= INT64_MAX ? (int64_t)u : -1 - (int64_t)(UINT64_MAX - u);
}
static int add64(int64_t a, int64_t b, int64_t *v) {
  if ((b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b))
    return 0;
  *v = a + b;
  return 1;
}
int wrist_init(wrist_context *c, const uint8_t mac[6], wrist_side side,
               const wrist_callbacks *cb) {
  if (!c || !mac_ok(mac) || (unsigned)side > WRIST_SIDE_RIGHT)
    return WRIST_INVALID;
  memset(c, 0, sizeof(*c));
  memcpy(c->mac, mac, 6);
  c->side = side;
  if (cb)
    c->cb = *cb;
  return WRIST_OK;
}
void wrist_reset(wrist_context *c) {
  if (!c)
    return;
  uint8_t mac[6];
  memcpy(mac, c->mac, 6);
  wrist_callbacks cb = c->cb;
  wrist_side side = c->side;
  (void)wrist_init(c, mac, side, &cb);
}
size_t wrist_usb_command(uint8_t *out, size_t cap, unsigned stream,
                         const uint8_t mac[6], const uint8_t *p, size_t len) {
  static const uint8_t zero[6] = {0};
  if (!out || !mac || len > 1044 || cap < 14 + len || (len && !p) ||
      (stream != 3 && stream != 4 && stream != 5 && stream != 7 &&
       (stream < 10 || stream > 14)))
    return 0;
  if (stream == 7 && (len != 2 || p[0] != 1 || (p[1] != 1 && p[1] != 2)))
    return 0;
  if (!mac_ok(mac) && (memcmp(mac, zero, 6) || stream != 4 || len))
    return 0;
  memcpy(out, "NBC1", 4);
  out[4] = 1;
  out[5] = (uint8_t)stream;
  memcpy(out + 6, mac, 6);
  wr(out + 12, len, 2);
  if (len)
    memcpy(out + 14, p, len);
  return 14 + len;
}
size_t wrist_wifi_nack(uint8_t *out, size_t cap, unsigned stream,
                       uint16_t first, uint16_t last) {
  unsigned span = (uint16_t)(last - first);
  if (!out || cap < 8 || (stream != 1 && stream != 2) ||
      span >= (stream == 1 ? 200U : 4U))
    return 0;
  out[0] = 0xee;
  out[1] = 1;
  out[2] = stream == 1 ? 1 : (span ? 4 : 2);
  wr(out + 3, first, 2);
  wr(out + 5, last, 2);
  out[7] = 0x55;
  return 8;
}
size_t wrist_wifi_imu_group(uint8_t *out, size_t cap, const uint8_t mac[6],
                            unsigned points) {
  if (!out || cap < 12 || !mac_ok(mac) || (points != 5 && points != 20))
    return 0;
  memcpy(out, "IMUB\1", 5);
  out[5] = (uint8_t)points;
  memcpy(out + 6, mac, 6);
  return 12;
}
static void clear_history(wrist_context *c) {
  memset(c->have_seq, 0, sizeof(c->have_seq));
  memset(c->recent_used, 0, sizeof(c->recent_used));
  memset(c->recent_next, 0, sizeof(c->recent_next));
  memset(&c->emg_fragment, 0, sizeof(c->emg_fragment));
  memset(&c->imu_fragment, 0, sizeof(c->imu_fragment));
  c->sync_valid = c->sync_source = c->have_quality = 0;
  c->pending = 0;
}
static int64_t ptp_offset(const wrist_context *c, int64_t device) {
  int64_t limit = (device - c->effective_us) / 2000;
  int64_t change = c->offset_us - c->initial_offset;
  return c->initial_offset + (change > limit ? limit : change < -limit ? -limit : change);
}
static int synced(wrist_context *c, uint32_t low, uint64_t now, int64_t *host) {
  if (!c->sync_valid || now < c->sync_at || now - c->sync_at > 3000000)
    return 0;
  uint32_t u = low - (uint32_t)c->anchor_us;
  int64_t delta = u < 0x80000000U ? (int64_t)u : (int64_t)u - 4294967296LL,
          full;
  if (c->sync_source >= 0x43) {
    uint64_t age = now - c->sync_at;
    if (age >= 3000000 || delta < 0 || delta >= 3000000 ||
        delta > (int64_t)age + 500000)
      return 0;
    full = c->anchor_us + delta;
    if (full < c->effective_us)
      return 0;
    if (full > c->high_us)
      c->high_us = full;
    return add64(full, ptp_offset(c, full), host);
  }
  return delta >= -4000000 && delta <= 4000000 &&
         add64(c->anchor_us, delta, &full) && add64(full, c->offset_us, host);
}
static int duplicate(wrist_context *c, unsigned stream, uint16_t seq,
                     uint32_t stamp, unsigned index) {
  unsigned k = stream - 1;
  uint64_t id = ((uint64_t)stamp << 24) | ((uint64_t)seq << 8) | index;
  for (unsigned i = 0; i < c->recent_used[k]; i++)
    if (c->recent[k][i] == id) {
      c->duplicates++;
      return 1;
    }
  c->recent[k][c->recent_next[k]] = id;
  c->recent_next[k] = (c->recent_next[k] + 1) % 512;
  if (c->recent_used[k] < 512)
    c->recent_used[k]++;
  if (stream == 1 || index == 0) {
    if (c->have_seq[k]) {
      unsigned step = (uint16_t)(seq - c->last_seq[k]);
      if (step && step < 32768) {
        if (k == 0)
          c->emg_gap_observations += step - 1;
        else
          c->imu_gap_observations += step - 1;
        c->last_seq[k] = seq;
      }
    } else {
      c->last_seq[k] = seq;
      c->have_seq[k] = 1;
    }
  }
  return 0;
}
static int emit_emg(wrist_context *c, const uint8_t *p, size_t len, int compact,
                    uint64_t now) {
  wrist_emg rows[64];
  size_t n;
  int rc = wrist_decode_emg(p, len, compact, rows, 64, &n);
  if (rc < 0)
    return rc;
  for (size_t i = 0; i < n; i++)
    if (!duplicate(c, 1, rows[i].seq, rows[i].device_us, 0)) {
      int64_t host = 0;
      int valid = synced(c, rows[i].device_us, now, &host);
      c->emg_samples++;
      if (c->cb.emg)
        c->cb.emg(c->cb.user, rows + i, valid, host);
    }
  return WRIST_OK;
}
static int ptp_receive(wrist_context *c, const uint8_t *p, uint64_t now) {
  uint16_t seq = (uint16_t)rd(p + 3, 2);
  int64_t ref = i64(p + 5), offset = i64(p + 13), rtt = i64(p + 21), utc;
  int predicted = p[2] == 0x44;
  if (ref < 0 || ref > 1000000000000000LL || !add64(ref, offset, &utc) ||
      utc != i64(p + 29) || utc < 946684800000000LL || utc >= 7258118400000000LL ||
      rtt < 0 || rtt > 120000 || predicted != (rtt > 40000))
    return WRIST_INVALID;
  int continuous = 0;
  if (c->sync_source >= 0x43) {
    unsigned step = (uint16_t)(seq - c->ptp_seq);
    if (!step || step >= 32768 || ref <= c->anchor_us || now < c->sync_at)
      return WRIST_INVALID;
    continuous = ref - c->anchor_us < 3000000 && now - c->sync_at < 3000000;
  }
  if (predicted) {
    if (!continuous || !c->have_quality || ref - c->quality_ref > 5000000 ||
        now - c->quality_at > 5000000)
      return WRIST_INVALID;
    int64_t limit = (ref - c->anchor_us) / 10000 + 1;
    if (offset < c->offset_us - limit || offset > c->offset_us + limit)
      return WRIST_INVALID;
  }
  if (!continuous) {
    c->have_quality = 0;
    c->high_us = -1;
  }
  if (rtt <= 12000) {
    c->have_quality = 1;
    c->quality_at = now;
    c->quality_ref = ref;
  }
  int64_t start = ref > c->high_us ? ref : c->high_us + 1;
  c->initial_offset = continuous ? ptp_offset(c, start) : offset;
  c->effective_us = start;
  c->anchor_us = ref;
  c->offset_us = offset;
  c->ptp_seq = seq;
  c->sync_source = p[2];
  c->sync_at = now;
  c->sync_valid = 1;
  c->pending = 0;
  return WRIST_OK;
}
static int sync_receive(wrist_context *c, const uint8_t *p, size_t len,
                        int64_t host, uint64_t now, int usb) {
  if (len < 3 || p[0] != 0xdd || p[1] != 1)
    return WRIST_INVALID;
  if (!usb && len == 37 && (p[2] == 0x43 || p[2] == 0x44))
    return ptp_receive(c, p, now);
  if (c->sync_source >= 0x43)
    return WRIST_INVALID;
  if (len == 13 && p[2] == 0x40) {
    int64_t t0 = i64(p + 5);
    if (t0 < 0)
      return WRIST_INVALID;
    if (c->have_t0 && t0 < c->last_t0)
      clear_history(c);
    c->have_t0 = 1;
    c->last_t0 = t0;
    c->pending = 1;
    c->pending_t0 = t0;
    c->pending_seq = (uint16_t)rd(p + 3, 2);
    c->pending_at = now;
    uint8_t reply[43], payload[29] = {0xdd, 1, 0x41};
    wr(payload + 3, c->pending_seq, 2);
    wr(payload + 5, (uint64_t)t0, 8);
    wr(payload + 13, (uint64_t)host, 8);
    wr(payload + 21,
       (uint64_t)(c->cb.host_clock_us ? c->cb.host_clock_us(c->cb.user) : host),
       8);
    if (!c->cb.write) {
      c->pending = 0;
      return WRIST_IO;
    }
    const uint8_t *send = payload;
    size_t size = 29;
    if (usb) {
      size = wrist_usb_command(reply, sizeof(reply), 3, c->mac, payload, 29);
      send = reply;
    }
    if (c->cb.write(c->cb.user, 3, send, size)) {
      c->pending = 0;
      return WRIST_IO;
    }
    return WRIST_OK;
  }
  if (len != 37 || p[2] != 0x42 || !c->pending ||
      rd(p + 3, 2) != c->pending_seq)
    return WRIST_INVALID;
  c->pending = 0;
  if (now < c->pending_at || now - c->pending_at > 500000)
    return WRIST_EXPIRED;
  int64_t t3 = i64(p + 5), offset = i64(p + 13), rtt = i64(p + 21), sum;
  if (t3 < c->pending_t0 || rtt < 0 || rtt > 500000 ||
      !add64(t3, offset, &sum) || sum != i64(p + 29))
    return WRIST_INVALID;
  c->sync_source = 0x42;
  c->anchor_us = t3;
  c->offset_us = offset;
  c->sync_at = now;
  c->sync_valid = 1;
  return WRIST_OK;
}
/* Check every inner packet before emitting any callbacks. */
static int imu_replay(wrist_context *c, const uint8_t *p, size_t len,
                      int64_t host, uint64_t now) {
  size_t pos = 3, count = 0, sizes[4];
  uint16_t next = 0;
  while (pos + 2 <= len && count < 4) {
    wrist_imu rows[WRIST_MAX_IMU];
    size_t n, size = rd(p + pos, 2);
    pos += 2;
    if (size > len - pos ||
        wrist_decode_imu(p + pos, size, rows, WRIST_MAX_IMU, &n) != WRIST_OK ||
        (count && rows[0].packet_seq != next))
      return WRIST_INVALID;
    next = (uint16_t)(rows[0].packet_seq + 1);
    sizes[count++] = size;
    pos += size;
  }
  if (!count || pos != len)
    return WRIST_INVALID;
  pos = 3;
  for (size_t i = 0; i < count; ++i) {
    wrist_receive(c, 2, p + pos + 2, sizes[i], host, now, 0);
    pos += 2 + sizes[i];
  }
  return WRIST_OK;
}
int wrist_receive(wrist_context *c, unsigned stream, const uint8_t *p,
                  size_t len, int64_t host, uint64_t now, int usb) {
  if (!c || (!p && len))
    return WRIST_INVALID;
  int rc = WRIST_OK;
  if (stream == 1)
    rc = emit_emg(c, p, len, 0, now);
  else if (stream == 2 && !usb && len >= 3 && !memcmp(p, "IR\1", 3))
    rc = imu_replay(c, p, len, host, now);
  else if (stream == 2) {
    wrist_imu rows[24];
    size_t n;
    rc = wrist_decode_imu(p, len, rows, 24, &n);
    if (rc == 0)
      for (size_t i = 0; i < n; i++)
        if (!duplicate(c, 2, rows[i].packet_seq, rows[i].device_us,
                       rows[i].index)) {
          int64_t mapped = 0;
          int valid = synced(c, rows[i].device_us, now, &mapped) &&
                      (rows[i].time_flags & 1) && !(rows[i].time_flags & 8);
          c->imu_samples++;
          if (c->cb.imu)
            c->cb.imu(c->cb.user, rows + i, valid, mapped);
        }
  } else if (stream == 3)
    rc = sync_receive(c, p, len, host, now, usb);
  else if (c->cb.control)
    c->cb.control(c->cb.user, stream, p, len);
  if (rc < 0)
    c->decode_errors++;
  return rc;
}
int wrist_usb_feed(wrist_context *c, const uint8_t *p, size_t len, int64_t host,
                   uint64_t now) {
  if (!c || (!p && len))
    return WRIST_INVALID;
  int result = 0;
  for (size_t i = 0; i < len; i++) {
    c->cdc[c->cdc_used++] = p[i];
    for (;;) {
      if (c->cdc_used < 4)
        break;
      if (memcmp(c->cdc, "NBU1", 4)) {
        memmove(c->cdc, c->cdc + 1, --c->cdc_used);
        continue;
      }
      if (c->cdc_used < 28)
        break;
      unsigned stream = c->cdc[5];
      size_t size = rd(c->cdc + 26, 2);
      if (c->cdc[4] != 1 || stream < 1 || stream > 14 || size > 1408) {
        memmove(c->cdc, c->cdc + 1, --c->cdc_used);
        continue;
      }
      if (c->cdc_used < 28 + size)
        break;
      if (!memcmp(c->cdc + 6, c->mac, 6)) {
        int rc = wrist_receive(c, stream, c->cdc + 28, size, host, now, 1);
        if (rc < 0)
          result = rc;
      }
      c->cdc_used = 0;
      break;
    }
  }
  return result;
}
int wrist_ble_feed(wrist_context *c, unsigned stream, const uint8_t *p,
                   size_t len, int64_t host, uint64_t now) {
  if (!c || !p || !len || len > 244)
    return WRIST_INVALID;
  if (stream == 3) {
    if (len >= 3 && (p[2] == 0x43 || p[2] == 0x44))
      return WRIST_INVALID;
    return wrist_receive(c, 3, p, len, host, now, 0);
  }
  if (stream != 1 && stream != 2)
    return WRIST_INVALID;
  wrist_fragment *f = stream == 1 ? &c->emg_fragment : &c->imu_fragment;
  if (stream == 2 && p[0] == 0xbb) {
    f->used = 0;
    if (len < 10 || p[9] != 20) {
      c->decode_errors++;
      return WRIST_INVALID;
    }
    return wrist_receive(c, 2, p, len, host, now, 0);
  }
  int bad = len < 13 || p[0] != (stream == 1 ? 0xf2 : 0xf3);
  unsigned total = 0, offset = 0;
  uint16_t seq = 0;
  uint32_t crc = 0;
  if (!bad) {
    seq = (uint16_t)rd(p + 2, 2);
    total = rd(p + 4, 2);
    offset = rd(p + 6, 2);
    crc = rd(p + 8, 4);
    size_t remain = offset < total ? total - offset : 0;
    size_t take = remain < 232 ? remain : 232;
    bad = offset != 232U * p[1] || offset >= total ||
          total > (stream == 1 ? 904 : 761) ||
          total < (stream == 1 ? 10 : 245) || len != 12 + take;
  }
  if (!bad && p[1] == 0) {
    f->used = 0;
    f->total = total;
    f->seq = seq;
    f->crc = crc;
    f->started = now;
  }
  if (!bad)
    bad = f->total != total || f->seq != seq || f->crc != crc ||
          f->used != offset || now < f->started || now - f->started > 500000;
  if (bad) {
    f->used = 0;
    f->total = 0;
    c->decode_errors++;
    return WRIST_INVALID;
  }
  memcpy(f->data + f->used, p + 12, len - 12);
  f->used += len - 12;
  if (f->used != f->total)
    return WRIST_MORE;
  size_t size = f->used;
  f->used = 0;
  f->total = 0;
  if (wrist_crc32(f->data, size) != crc ||
      (stream == 1 ? (f->data[1] != 16 || rd(f->data + 2, 2) != seq)
                   : (f->data[9] != 20 || rd(f->data + 3, 2) != seq))) {
    c->decode_errors++;
    return WRIST_INVALID;
  }
  if (stream == 2)
    return wrist_receive(c, 2, f->data, size, host, now, 0);
  int rc = emit_emg(c, f->data, size, 1, now);
  if (rc < 0)
    c->decode_errors++;
  return rc;
}
int wrist_wifi_discovery(const wrist_context *c, const uint8_t *p, size_t len) {
  if (!c || !p || len != 26 || memcmp(p, "EMG_DEVICE_V2|", 14))
    return 0;
  static const char hex[] = "0123456789ABCDEF";
  for (unsigned i = 0; i < 6; i++)
    if (p[14 + 2 * i] != (uint8_t)hex[c->mac[i] >> 4] ||
        p[15 + 2 * i] != (uint8_t)hex[c->mac[i] & 15])
      return 0;
  return 1;
}
int wrist_ble_info(const uint8_t *p, size_t len, int subscribed,
                   uint32_t *epoch) {
  if (!p || !epoch || len != 48 || memcmp(p, "R6F2", 4) ||
      (rd(p + 4, 4) != 2000 && rd(p + 4, 4) != 4000) ||
      rd(p + 8, 2) < 247 || p[18] != 16 ||
      (p[19] != 10 && p[19] != 11) || p[17] & 128 || (p[17] & 12) != 12 ||
      (subscribed && (p[17] & 3) != 3) || !rd(p + 20, 4))
    return WRIST_INVALID;
  *epoch = rd(p + 20, 4);
  return WRIST_OK;
}

size_t wrist_ble_mode_request(uint8_t *out, size_t capacity, unsigned mode) {
  if (!out || capacity < 2 || (mode != 0 && mode != 2 && mode != 3))
    return 0;
  out[0] = 1;
  out[1] = (uint8_t)mode;
  return 2;
}
