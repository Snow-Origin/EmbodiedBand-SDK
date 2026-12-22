/** @file hand_identity.c
 * @brief V1.68 只读手别报文编解码。连接和来源核对由调用方完成。
 */
#include "internal.h"

size_t wrist_hand_request(uint8_t *out, size_t cap, wrist_hand_link link,
                          uint32_t request_id, const uint8_t mac[6]) {
  uint8_t payload[6] = {1, 13};
  if (!out || !mac || !request_id)
    return 0;
  wr(payload + 2, request_id, 4);
  switch (link) {
  case WRIST_HAND_USB:
    payload[1] = 15;
    return wrist_usb_command(out, cap, 10, mac, payload, sizeof(payload));
  case WRIST_HAND_DONGLE:
    return wrist_usb_command(out, cap, 13, mac, payload + 2, 4);
  case WRIST_HAND_WIFI:
    if (cap < 14)
      return 0;
    memcpy(out, "XJHG", 4);
    memcpy(out + 4, payload + 2, 4);
    memcpy(out + 8, mac, 6);
    return 14;
  default:
    return 0;
  }
}

int wrist_hand_reply(wrist_hand_link link, uint32_t request_id,
                     const uint8_t *data, size_t len, uint8_t *hand_id,
                     uint8_t factory_mac[6]) {
  uint8_t token[4];
  uint8_t id;
  const uint8_t *identity = NULL;
  if (!data || !hand_id || (link != WRIST_HAND_BLE && !request_id))
    return WRIST_INVALID;
  wr(token, request_id, 4);
  switch (link) {
  case WRIST_HAND_USB:
    if (len != 16 || data[0] != 1 || data[1] != 15 ||
        memcmp(data + 2, token, 4))
      return WRIST_INVALID;
    if (data[6] != 2 || data[9] != 0 ||
        !((data[7] == 3 && data[8] == 0x1c) ||
          (data[7] == 4 && data[8] == 0x89) ||
          ((data[7] == 0 || data[7] == 255) && data[8] == 0)))
      return WRIST_INVALID;
    id = data[7] == 255 ? 255 : data[8];
    if (factory_mac)
      memcpy(factory_mac, data + 10, 6);
    break;
  case WRIST_HAND_DONGLE:
    if (len != 12 || memcmp(data, token, 4))
      return WRIST_INVALID;
    identity = data + 4;
    break;
  case WRIST_HAND_WIFI:
    if (len != 16 || memcmp(data, "XJHG", 4) || memcmp(data + 4, token, 4))
      return WRIST_INVALID;
    identity = data + 8;
    break;
  case WRIST_HAND_BLE:
    if (len != 8)
      return WRIST_INVALID;
    identity = data;
    break;
  default:
    return WRIST_INVALID;
  }
  if (identity) {
    if (identity[0] != 1)
      return WRIST_INVALID;
    id = identity[1];
  }
  if (id != 0 && id != 0x1c && id != 0x89 && id != 255)
    return WRIST_INVALID;
  if (factory_mac && identity)
    memcpy(factory_mac, identity + 2, 6);
  *hand_id = id;
  return WRIST_OK;
}
