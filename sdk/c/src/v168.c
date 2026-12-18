#include "internal.h"

static int numeric_sn(const uint8_t *sn) {
  unsigned n = 0;
  int nonzero = 0;
  while (n < 11 && sn[n]) {
    if (sn[n] < '0' || sn[n] > '9')
      return 0;
    if (n >= 6 && sn[n] != '0')
      nonzero = 1;
    n++;
  }
  if (n < 10 || sn[n] || !nonzero || sn[0] != '0' || sn[1] != '2')
    return 0;
  int week = (sn[4] - '0') * 10 + sn[5] - '0';
  return week >= 1 && week <= 53 ? (int)n : 0;
}

static int address_ok(const uint8_t *mac) {
  static const uint8_t zero[6] = {0};
  return mac && !(mac[0] & 1) && memcmp(mac, zero, 6);
}

int wrist_parse_status(const uint8_t *p, size_t len, const uint8_t mac[6],
                       wrist_status *out) {
  static const char hex[] = "0123456789ABCDEF";
  if (!p || !out || !address_ok(mac) || len != 69 || p[0] != 1 ||
      p[1] != 1 || p[36])
    return WRIST_INVALID;
  for (unsigned i = 0; i < 12; i++) {
    unsigned c = p[24 + i];
    if (c >= 'a' && c <= 'f')
      c -= 'a' - 'A';
    if (c != (unsigned)hex[(mac[i / 2] >> (i % 2 ? 0 : 4)) & 15])
      return WRIST_INVALID;
  }
  wrist_status status = {0};
  memcpy(status.sn, p + 7, (size_t)numeric_sn(p + 7));
  for (unsigned i = 0; i < 32 && p[37 + i]; i++) {
    if (p[37 + i] < 32 || p[37 + i] > 126)
      return WRIST_INVALID;
    status.firmware[i] = (char)p[37 + i];
  }
  status.flags = p[2];
  uint32_t mv = rd(p + 3, 4);
  status.battery_mv = mv && mv < 65535 ? (int32_t)mv : -1;
  *out = status;
  return WRIST_OK;
}

static int decode_identity(uint8_t id, int code, wrist_hand *out) {
  wrist_hand hand = {WRIST_SIDE_UNKNOWN, id, code};
  int expected = 0;
  if (id == 3) {
    hand.side = WRIST_SIDE_LEFT;
    expected = 0x1c;
  } else if (id == 4) {
    hand.side = WRIST_SIDE_RIGHT;
    expected = 0x89;
  } else if (id != 0 && id != 255) {
    return WRIST_INVALID;
  }
  if (code != -1 && code != expected)
    return WRIST_INVALID;
  *out = hand;
  return WRIST_OK;
}

int wrist_parse_usb_hand(const uint8_t *p, size_t len, const uint8_t mac[6],
                         uint32_t token, int legacy, wrist_hand *out) {
  if (!p || !out || !token || !address_ok(mac) || len != (legacy ? 7u : 16u) ||
      p[0] != 1 || p[1] != (legacy ? 13 : 15) || rd(p + 2, 4) != token)
    return WRIST_INVALID;
  if (legacy)
    return decode_identity(p[6], -1, out);
  if (p[6] != 2 || memcmp(p+10, mac, 6))
    return WRIST_INVALID;
  return decode_identity(p[7], (int)rd(p+8, 2), out);
}

size_t wrist_hand_code_request(uint8_t *out, size_t cap, wrist_hand_link link,
                               uint32_t token, const uint8_t mac[6]) {
  if (!out || !token || !address_ok(mac))
    return 0;
  if (link == WRIST_HAND_USB)
    return wrist_hand_request(out, cap, link, token, mac);
  if (link == WRIST_HAND_DONGLE) {
    uint8_t bytes[4];
    wr(bytes, token, 4);
    return wrist_usb_command(out, cap, 14, mac, bytes, 4);
  }
  if (link != WRIST_HAND_WIFI || cap < 14)
    return 0;
  memcpy(out, "XJHC", 4);
  wr(out+4, token, 4);
  memcpy(out+8, mac, 6);
  return 14;
}

int wrist_parse_radio_hand(wrist_hand_link link, uint32_t token,
                           const uint8_t *data, size_t len,
                           const uint8_t expected_factory[6],
                           wrist_hand *out, uint8_t factory[6]) {
  if (!data || !out || (link != WRIST_HAND_BLE && !token))
    return WRIST_INVALID;
  if (link == WRIST_HAND_WIFI) {
    if (!((len == 18 && !memcmp(data, "XJHC", 4)) ||
          (len == 16 && !memcmp(data, "XJHG", 4))))
      return WRIST_INVALID;
    data += 4;
    len -= 4;
  }
  if (link == WRIST_HAND_WIFI || link == WRIST_HAND_DONGLE) {
    if (len < 4 || rd(data, 4) != token)
      return WRIST_INVALID;
    data += 4;
    len -= 4;
  } else if (link != WRIST_HAND_BLE) {
    return WRIST_INVALID;
  }
  if (!((len == 10 && data[0] == 2) || (len == 8 && data[0] == 1)))
    return WRIST_INVALID;
  const uint8_t *mac = data + len - 6;
  if (!address_ok(mac) || (expected_factory && memcmp(expected_factory, mac, 6)))
    return WRIST_INVALID;
  if (decode_identity(data[1], len == 10 ? (int)rd(data+2, 2) : -1, out))
    return WRIST_INVALID;
  if (factory)
    memcpy(factory, mac, 6);
  return WRIST_OK;
}

unsigned wrist_electrode(unsigned column) {
  static const uint8_t ids[16] = {16,15,14,2,4,6,8,10,12,1,3,5,7,9,11,13};
  return column < 16 ? ids[column] : 0;
}

double wrist_emg_uv(int32_t counts) {
  return counts * (2400000.0 / (12 * 8388608.0));
}

int wrist_imu_si(const int16_t axes[9], double out[9]) {
  if (!axes || !out)
    return WRIST_INVALID;
  for (unsigned i = 0; i < 3; i++) {
    out[i] = axes[i] * 0.000488 * 9.80665;
    out[3+i] = axes[3+i] * 0.14 * (3.141592653589793 / 180);
    out[6+i] = axes[6+i] * 1.5e-7;
  }
  return WRIST_OK;
}
