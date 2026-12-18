/** @file test_sdk.c
 * @brief 用合成数据检查解码、坏包、分包、设备地址和时间处理。
 */
#include "vectors.h"
#include "wrist_sdk.h"
#include <limits.h>
#include <stdio.h>
#include <string.h>
#define CHECK(x)                                                               \
  do {                                                                         \
    if (!(x)) {                                                                \
      fprintf(stderr, "line %d: %s\n", __LINE__, #x);                          \
      return 1;                                                                \
    }                                                                          \
  } while (0)
static uint32_t rd(const uint8_t *p, unsigned n) {
  uint32_t v = 0;
  for (unsigned i = 0; i < n; i++)
    v |= (uint32_t)p[i] << (8 * i);
  return v;
}
static void put(uint8_t *p, uint64_t v, unsigned n) {
  for (unsigned i = 0; i < n; i++)
    p[i] = (uint8_t)(v >> (8 * i));
}
static int32_t s24(const uint8_t *p) {
  uint32_t v = ((uint32_t)p[0] << 16) | ((uint32_t)p[1] << 8) | p[2];
  return v & 0x800000 ? (int32_t)v - 16777216 : (int32_t)v;
}
static int16_t s16(const uint8_t *p) {
  uint32_t v = rd(p, 2);
  return (int16_t)(v < 32768 ? (int32_t)v : (int32_t)v - 65536);
}
static uint32_t crc32(const uint8_t *p, size_t n) {
  uint32_t crc = ~0U;
  for (size_t i = 0; i < n; i++) {
    crc ^= p[i];
    for (unsigned b = 0; b < 8; b++)
      crc = (crc >> 1) ^ (0xedb88320U & (0U - (crc & 1)));
  }
  return ~crc;
}
static unsigned received, valid_count;
static int64_t mapped;
static uint8_t reply[64];
static size_t reply_size;
static void emg(void *u, const wrist_emg *s, int valid, int64_t host) {
  (void)u;
  (void)s;
  received++;
  if (valid) {
    valid_count++;
    mapped = host;
  }
}
static int write_reply(void *u, unsigned stream, const uint8_t *p, size_t n) {
  (void)u;
  (void)stream;
  if (n > sizeof(reply))
    return -1;
  memcpy(reply, p, n);
  reply_size = n;
  return 0;
}
static int codec_tests(void) {
  for (size_t k = 0; k < sizeof(vectors) / sizeof(vectors[0]); k++) {
    const vector *v = vectors + k;
    size_t n = 999;
    uint8_t bad[4096];
    CHECK(v->length <= sizeof(bad));
    if (v->stream == 1) {
      wrist_emg out[64];
      CHECK(wrist_decode_emg(v->wire, v->length, 0, out, 64, &n) == 0);
      CHECK(n == v->expected_length / 64);
      for (size_t i = 0; i < n; i++) {
        const uint8_t *p = v->expected + 64 * i;
        CHECK(out[i].seq == rd(p + 2, 2) && out[i].device_us == rd(p + 4, 4));
        CHECK(!memcmp(out[i].status, p + 9, 3) &&
              !memcmp(out[i].status + 3, p + 36, 3));
        for (unsigned c = 0; c < 16; c++)
          CHECK(out[i].counts[c] == s24(p + 12 + 27 * (c / 8) + 3 * (c % 8)));
      }
      CHECK(wrist_decode_emg(v->wire, v->length, 0, out, 0, &n) ==
                WRIST_CAPACITY &&
            n == 0);
      for (size_t cut = 0; cut < v->length; cut++) {
        memset(out, 0x5a, sizeof(out));
        int rc = wrist_decode_emg(v->wire, cut, 0, out, 64, &n);
        CHECK(rc < 0 && n == 0);
        CHECK(((uint8_t *)out)[0] == 0x5a);
      }
    } else {
      wrist_imu out[24];
      CHECK(wrist_decode_imu(v->wire, v->length, out, 24, &n) == 0);
      const uint8_t *p = v->expected;
      unsigned h = p[1] == 6 ? 14 : 20;
      CHECK(n == p[9]);
      for (unsigned i = 0; i < n; i++) {
        CHECK(out[i].packet_seq == rd(p + 3, 2) && out[i].index == i);
        CHECK(out[i].device_us == rd(p + h + 28 * n + 9 * i, 4) &&
              out[i].mag_device_us == rd(p + h + 28 * n + 9 * i + 4, 4));
        CHECK(out[i].time_flags == p[h + 28 * n + 9 * i + 8]);
        for (unsigned c = 0; c < 9; c++)
          CHECK(out[i].axes[c] == s16(p + h + 20 * i + 2 * c));
        for (unsigned c = 0; c < 4; c++)
          CHECK(out[i].q15[c] == s16(p + h + 20 * n + 8 * i + 2 * c));
        CHECK(!memcmp(out[i].battery, p + 10, h - 10));
      }
      for (size_t cut = 0; cut < v->length; cut++)
        CHECK(wrist_decode_imu(v->wire, cut, out, 24, &n) < 0 && n == 0);
    }
    if (v->wire[0] == 'R' || v->wire[0] == 'E' || v->stream == 2) {
      memcpy(bad, v->wire, v->length);
      bad[v->length - 1] ^= 1;
      wrist_emg e[64];
      wrist_imu m[24];
      CHECK((v->stream == 1 ? wrist_decode_emg(bad, v->length, 0, e, 64, &n)
                            : wrist_decode_imu(bad, v->length, m, 24, &n)) < 0);
    }
  }
  return 0;
}
static int framing_tests(void) {
  uint8_t mac[6] = {2, 0, 0, 0, 0, 1};
  wrist_context ctx;
  wrist_callbacks cb;
  memset(&cb, 0, sizeof(cb));
  cb.emg = emg;
  cb.write = write_reply;
  CHECK(wrist_init(&ctx, mac, WRIST_SIDE_LEFT, &cb) == 0);
  const vector *v = vectors;
  uint8_t frame[1436];
  CHECK(v->length < 1408);
  memcpy(frame, "NBU1", 4);
  frame[4] = 1;
  frame[5] = 1;
  memcpy(frame + 6, mac, 6);
  memset(frame + 12, 0, 14);
  put(frame + 26, v->length, 2);
  memcpy(frame + 28, v->wire, v->length);
  for (size_t split = 0; split <= v->length + 28; split++) {
    wrist_reset(&ctx);
    received = 0;
    CHECK(wrist_usb_feed(&ctx, frame, split, 0, 100) == 0);
    CHECK(wrist_usb_feed(&ctx, frame + split, v->length + 28 - split, 0, 100) ==
          0);
    CHECK(received == 16);
    CHECK(wrist_usb_feed(&ctx, frame, v->length + 28, 0, 101) == 0);
    CHECK(received == 16 && ctx.duplicates == 16);
  }
  wrist_reset(&ctx);
  received = 0;
  frame[6] = 4;
  CHECK(wrist_usb_feed(&ctx, frame, v->length + 28, 0, 100) == 0 &&
        received == 0);
  frame[6] = 2;
  CHECK(wrist_wifi_discovery(
            &ctx, (const uint8_t *)"EMG_DEVICE_V2|020000000001", 26) == 1);
  CHECK(wrist_wifi_discovery(
            &ctx, (const uint8_t *)"EMG_DEVICE_V2|020000000002", 26) == 0);
  uint8_t req[13] = {0xdd, 1, 0x40};
  put(req + 3, 7, 2);
  put(req + 5, 0xfffffffeU, 8);
  CHECK(wrist_receive(&ctx, 3, req, 13, 1000000000LL, 100, 1) == 0);
  CHECK(reply_size == 43 && !memcmp(reply, "NBC1", 4));
  uint8_t result[37] = {0xdd, 1, 0x42};
  put(result + 3, 7, 2);
  put(result + 5, 0xfffffffeU, 8);
  put(result + 13, 1000, 8);
  put(result + 21, 10, 8);
  put(result + 29, 0xfffffffeULL + 1000, 8);
  CHECK(wrist_receive(&ctx, 3, result, 37, 0, 200, 1) == 0 && ctx.sync_valid);
  wrist_emg e[64];
  size_t count;
  CHECK(wrist_decode_emg(v->wire, v->length, 0, e, 64, &count) == 0);
  uint8_t raw[64] = {0xaa, 2};
  put(raw + 2, 1, 2);
  put(raw + 4, 3, 4);
  raw[8] = 2;
  raw[63] = 0x55;
  valid_count = 0;
  CHECK(wrist_receive(&ctx, 1, raw, 64, 0, 300, 1) == 0 && valid_count == 1 &&
        mapped == 4294968299LL);
  put(raw + 2, 2, 2);
  CHECK(wrist_receive(&ctx, 1, raw, 64, 0, 3000201, 1) == 0 &&
        valid_count == 1);
  put(req + 5, 100, 8);
  CHECK(wrist_receive(&ctx, 3, req, 13, 0, 4000000, 1) == 0 && !ctx.sync_valid);
  put(result + 5, INT64_MAX, 8);
  put(result + 13, 1, 8);
  put(result + 29, 0, 8);
  CHECK(wrist_receive(&ctx, 3, result, 37, 0, 4000100, 1) == WRIST_INVALID);
  wrist_reset(&ctx);
  const uint8_t *block = v->wire + 4;
  size_t length = v->length - 8;
  uint32_t crc = crc32(block, length);
  received = 0;
  for (size_t off = 0; off < length; off += 232) {
    uint8_t frag[244] = {0xf2};
    size_t take = length - off < 232 ? length - off : 232;
    frag[1] = (uint8_t)(off / 232);
    put(frag + 2, rd(block + 2, 2), 2);
    put(frag + 4, length, 2);
    put(frag + 6, off, 2);
    put(frag + 8, crc, 4);
    memcpy(frag + 12, block + off, take);
    int rc = wrist_ble_feed(&ctx, 1, frag, 12 + take, 0, 100);
    CHECK(rc == (off + take == length ? WRIST_OK : WRIST_MORE));
  }
  CHECK(received == 16);
  return 0;
}
static int hostile_tests(void) {
  uint32_t random = 20261124;
  uint8_t bytes[4096];
  wrist_emg e[64];
  wrist_imu m[24];
  for (unsigned iteration = 0; iteration < 4000; iteration++) {
    const vector *v = vectors + iteration % (sizeof(vectors) / sizeof(vectors[0]));
    size_t length = v->length;
    memcpy(bytes, v->wire, length);
    random = random * 1664525U + 1013904223U;
    size_t position = random % length;
    bytes[position] ^= (uint8_t)(1U << ((random >> 24) & 7));
    if (iteration & 1) {
      /* 重算外层CRC，让被改坏的内部字段也能进入解码检查。 */
      if (length >= 18 && !memcmp(bytes, "R6F2", 4))
        put(bytes + length - 4, crc32(bytes + 4, length - 8), 4);
      else if (length >= 20 && !memcmp(bytes, "ER", 2)) {
        memset(bytes + 14, 0, 4);
        put(bytes + 14, crc32(bytes, length), 4);
      } else if (v->stream == 2 && length > 4)
        put(bytes + length - 4, crc32(bytes, length - 4), 4);
    }
    size_t count = 999;
    int rc = v->stream == 1 ? wrist_decode_emg(bytes, length, 0, e, 64, &count)
                            : wrist_decode_imu(bytes, length, m, 24, &count);
    CHECK(rc <= 0);
    CHECK(rc == 0 ? count <= (v->stream == 1 ? 64U : 24U) : count == 0);
  }
  return 0;
}

static int wifi_tests(void) {
  wrist_context ctx;
  wrist_callbacks cb = {0};
  cb.emg = emg;
  uint8_t mac[] = {2, 0, 0, 0, 0, 1}, cmd[12];
  CHECK(!wrist_init(&ctx, mac, WRIST_SIDE_LEFT, &cb));
  CHECK(wrist_wifi_imu_group(cmd, 12, mac, 5) == 12 &&
        !memcmp(cmd, "IMUB\1\5", 6) && !memcmp(cmd + 6, mac, 6));
  CHECK(!wrist_wifi_imu_group(cmd, 12, mac, 10));
  CHECK(wrist_wifi_nack(cmd, 8, 2, 65535, 1) == 8 &&
        !memcmp(cmd, "\xee\1\4\xff\xff\1\0\x55", 8));
  CHECK(wrist_wifi_nack(cmd, 8, 2, 7, 7) == 8 && cmd[2] == 2);
  CHECK(!wrist_wifi_nack(cmd, 8, 2, 7, 11));
  CHECK(wrist_wifi_nack(cmd, 8, 1, 1, 200) == 8 && cmd[2] == 1);
  CHECK(!wrist_wifi_nack(cmd, 8, 1, 1, 201));

  uint8_t map[37] = {0xdd, 1, 0x44, 255, 255};
  int64_t offset = 1700000000000000LL;
  put(map + 5, 1000, 8);
  put(map + 13, offset, 8);
  put(map + 21, 50000, 8);
  put(map + 29, offset + 1000, 8);
  CHECK(wrist_receive(&ctx, 3, map, 37, 0, 1, 0) == WRIST_INVALID);
  map[2] = 0x43;
  CHECK(wrist_receive(&ctx, 3, map, 37, 0, 1, 0) == WRIST_INVALID);
  put(map + 21, 5000, 8);
  CHECK(wrist_ble_feed(&ctx, 3, map, 37, 0, 1) == WRIST_INVALID);
  CHECK(wrist_receive(&ctx, 3, map, 37, 0, 1, 1) == WRIST_INVALID);
  CHECK(!wrist_receive(&ctx, 3, map, 37, 0, 1, 0));
  CHECK(wrist_receive(&ctx, 3, map, 37, 0, 5, 0) == WRIST_INVALID);
  map[2] = 0x44;
  put(map + 3, 0, 2);
  put(map + 5, 1001000, 8);
  put(map + 21, 50000, 8);
  put(map + 29, offset + 1001000, 8);
  CHECK(!wrist_receive(&ctx, 3, map, 37, 0, 1000001, 0));
  CHECK(ctx.sync_source == 0x44 && ctx.quality_at == 1);
  uint8_t raw[64] = {0xaa, 2};
  raw[8] = 2;
  raw[63] = 0x55;
  valid_count = 0;
  put(raw + 4, 1002000, 4);
  CHECK(!wrist_receive(&ctx, 1, raw, 64, 0, 1002001, 0));
  CHECK(valid_count == 1 && mapped == offset + 1002000);
  raw[2] = 1;
  CHECK(!wrist_receive(&ctx, 1, raw, 64, 0, 4000001, 0) && valid_count == 1);

  uint8_t replay[777] = {'I', 'R', 1};
  for (unsigned i = 0; i < 2; ++i) {
    uint8_t *f = replay + 5 + 387 * i;
    put(f - 2, 385, 2);
    memcpy(f, "\xbb\6\x20", 3);
    put(f + 3, 65535 + i, 2);
    f[9] = 5;
    f[384] = 85;
  }
  CHECK(wrist_receive(&ctx, 2, replay, 776, 0, 0, 0) == WRIST_INVALID);
  CHECK(ctx.imu_samples == 0);
  CHECK(!wrist_receive(&ctx, 2, replay, 777, 0, 0, 0) && ctx.imu_samples == 10);
  return 0;
}

int main(void) {
  CHECK(wifi_tests() == 0);
  uint8_t mode[2];
  CHECK(wrist_ble_mode_request(mode, 2, 3) == 2 && mode[0] == 1 && mode[1] == 3);
  CHECK(wrist_ble_mode_request(mode, 2, 0) == 2 && mode[1] == 0);
  CHECK(wrist_ble_mode_request(mode, 2, 2) == 2 && mode[1] == 2);
  CHECK(!wrist_ble_mode_request(mode, 1, 0) && !wrist_ble_mode_request(mode, 2, 1));
  CHECK(!wrist_ble_mode_request(NULL, 2, 3) && !wrist_ble_mode_request(mode, 2, 256));
  CHECK(codec_tests() == 0);
  CHECK(framing_tests() == 0);
  CHECK(hostile_tests() == 0);
  printf("PASS: %zu independent codec vectors, all truncations, CRC, CDC "
         "splits, identity, duplicates, sync, BLE\n",
         sizeof(vectors) / sizeof(vectors[0]));
  return 0;
}
