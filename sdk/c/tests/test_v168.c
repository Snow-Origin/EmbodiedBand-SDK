#include "wrist_sdk.h"
#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed line %d: %s\n", __LINE__, #x); return 1; } } while (0)

/* 20-point v6 fixture from samples/protocol.json. */
static int test_f3(const uint8_t mac[6]) {
  wrist_context ctx;
  CHECK(!wrist_init(&ctx, mac, WRIST_SIDE_LEFT, NULL));
  uint8_t raw[755] = {0xbb,6,0x20,200,0,0xa0,0x86,1,0,20,0xd8,0x0e};
  for (unsigned i=0; i<20; ++i) {
    raw[414+i*8] = 255;
    raw[415+i*8] = 127;
    uint32_t stamp = 100000 + i*5000;
    for (unsigned j=0; j<4; ++j)
      raw[574+i*9+j] = raw[578+i*9+j] = (uint8_t)(stamp >> (8*j));
    raw[582+i*9] = 3;
  }
  raw[754] = 0x55;
  uint8_t pkt[244] = {0xf3,0,200,0,0xf3,2,0,0,6,0x11,0x20,0x5e};
  for (unsigned pass=0; pass<2; ++pass) {
    for (unsigned i=0; i<4; ++i) {
      unsigned offset = 232*i, size = i == 3 ? 59 : 232;
      pkt[1] = (uint8_t)i;
      pkt[6] = (uint8_t)offset;
      pkt[7] = (uint8_t)(offset >> 8);
      memcpy(pkt+12, raw+offset, size);
      if (!pass && i == 3)
        pkt[12] ^= 1;
      int result = wrist_ble_feed(&ctx, 2, pkt, 12+size, 0, 1000*(pass*4+i));
      CHECK(result == (i < 3 ? WRIST_MORE : pass ? WRIST_OK : WRIST_INVALID));
    }
    CHECK(ctx.imu_samples == 20*pass && ctx.decode_errors == 1);
  }
  return 0;
}

int main(void) {
  uint8_t mac[6] = {2,0,0,0,0,1}, cmd[32], action[2] = {1,1};
  CHECK(!test_f3(mac));
  CHECK(wrist_usb_command(cmd, sizeof(cmd), 7, mac, action, 2) == 16);
  CHECK(!memcmp(cmd, "NBC1\1\7", 6) && !memcmp(cmd+14, action, 2));
  action[1] = 2;
  CHECK(wrist_usb_command(cmd, 16, 7, mac, action, 2) == 16);
  CHECK(!wrist_usb_command(cmd, 15, 7, mac, action, 2));
  action[1] = 3;
  CHECK(!wrist_usb_command(cmd, 16, 7, mac, action, 2));

  wrist_status status;
  uint8_t body[69] = {1,1,174,60,15};
  memcpy(body+7, "02264800001", 11);
  memcpy(body+24, "020000000001", 12);
  memcpy(body+37, "0.3.7", 5);
  CHECK(wrist_parse_status(body, sizeof(body), mac, &status) == 0);
  CHECK(!strcmp(status.sn, "02264800001") && status.battery_mv == 3900);
  body[12] = '9';
  body[11] = '5';
  CHECK(!wrist_parse_status(body, 69, mac, &status) && !status.sn[0]);
  CHECK(wrist_parse_status(body, 68, mac, &status) == WRIST_INVALID);
  body[35] = '2';
  CHECK(wrist_parse_status(body, 69, mac, &status) == WRIST_INVALID);

  wrist_hand hand;
  uint8_t reply[16] = {1,15,55,0,0,0,2,3,28,0,2,0,0,0,0,1};
  CHECK(wrist_hand_request(cmd, 20, WRIST_HAND_USB, 55, mac) == 20);
  CHECK(!memcmp(cmd+14, reply, 6));
  CHECK(!wrist_parse_usb_hand(reply, 16, mac, 55, 0, &hand));
  CHECK(hand.side == WRIST_SIDE_LEFT && hand.hand_code == 28);
  CHECK(wrist_parse_usb_hand(reply, 16, mac, 56, 0, &hand) < 0);
  reply[8] = 137;
  CHECK(wrist_parse_usb_hand(reply, 16, mac, 55, 0, &hand) < 0);
  reply[7] = 4;
  CHECK(!wrist_parse_usb_hand(reply, 16, mac, 55, 0, &hand));
  CHECK(hand.side == WRIST_SIDE_RIGHT && hand.hand_code == 137);
  reply[15] = 2;
  CHECK(wrist_parse_usb_hand(reply, 16, mac, 55, 0, &hand) < 0);
  reply[1] = 13;
  reply[6] = 4;
  CHECK(!wrist_parse_usb_hand(reply, 7, mac, 55, 1, &hand));
  CHECK(hand.side == WRIST_SIDE_RIGHT && hand.hand_code == -1);
  CHECK(wrist_parse_usb_hand(reply, 7, mac, 55, 0, &hand) < 0);

  const uint8_t wifi[18] = {'X','J','H','C',55,0,0,0,2,4,137,0,2,0,0,0,0,1};
  const uint8_t old[8] = {1,3,2,0,0,0,0,1};
  uint8_t factory[6];
  CHECK(wrist_hand_code_request(cmd, sizeof(cmd), WRIST_HAND_WIFI, 55, mac) == 14);
  CHECK(!memcmp(cmd, wifi, 8) && !memcmp(cmd+8, mac, 6));
  CHECK(!wrist_parse_radio_hand(WRIST_HAND_WIFI, 55, wifi, 18, mac, &hand, factory));
  CHECK(hand.side == WRIST_SIDE_RIGHT && !memcmp(factory, mac, 6));
  CHECK(wrist_parse_radio_hand(WRIST_HAND_WIFI, 54, wifi, 18, mac, &hand, NULL) < 0);
  CHECK(wrist_hand_code_request(cmd, sizeof(cmd), WRIST_HAND_DONGLE, 55, mac) == 18);
  CHECK(cmd[5] == 14 && !memcmp(cmd+14, wifi+4, 4));
  CHECK(!wrist_parse_radio_hand(WRIST_HAND_DONGLE, 55, wifi+4, 14, mac, &hand, NULL));
  CHECK(!wrist_parse_radio_hand(WRIST_HAND_BLE, 0, wifi+8, 10, NULL, &hand, NULL));
  CHECK(hand.hand_code == 137);
  CHECK(!wrist_parse_radio_hand(WRIST_HAND_BLE, 0, old, 8, mac, &hand, NULL));
  CHECK(hand.hand_id == 3 && hand.hand_code == -1);
  CHECK(wrist_parse_radio_hand(WRIST_HAND_BLE, 0, wifi+8, 9, mac, &hand, NULL) < 0);
  CHECK(wrist_parse_radio_hand(WRIST_HAND_BLE, 0, wifi+8, 10, reply+10, &hand, NULL) < 0);

  wrist_imu sample;
  size_t n;
  uint8_t imu[391] = {187,7,32,1,0,12,0,0,0,1};
  imu[20] = 1;
  imu[38] = 5;
  imu[39] = 8;
  imu[220] = 255;
  imu[221] = 127;
  imu[300] = 12;
  imu[304] = 9;
  imu[308] = 7;
  imu[390] = 85;
  CHECK(!wrist_decode_imu(imu, sizeof(imu), &sample, 1, &n));
  CHECK(n == 1 && sample.q15[0] == 32767 && sample.device_us == 12);
  CHECK(sample.mag_device_us == 9 && sample.heading_unc_deg == 5 && sample.mag_gain8 == 8);
  CHECK(wrist_electrode(2) == 14 && wrist_electrode(8) == 12 && !wrist_electrode(16));
  CHECK(wrist_emg_uv(-8388608) == -200000);
  double si[9];
  CHECK(!wrist_imu_si(sample.axes, si) && si[0] > .00478 && si[0] < .00479);
  return 0;
}
