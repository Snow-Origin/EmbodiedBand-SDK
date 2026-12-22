/** @file internal.h
 * @brief 按协议读写字节，不依赖CPU的字节顺序或内存对齐。
 */
#ifndef WRIST_INTERNAL_H
#define WRIST_INTERNAL_H
#include "wrist_sdk.h"
#include <string.h>
static inline uint32_t rd(const uint8_t *p, unsigned n) {
  uint32_t v = 0;
  for (unsigned i = 0; i < n; i++)
    v |= (uint32_t)p[i] << (8 * i);
  return v;
}
static inline void wr(uint8_t *p, uint64_t v, unsigned n) {
  for (unsigned i = 0; i < n; i++)
    p[i] = (uint8_t)(v >> (8 * i));
}
static inline int32_t s24(const uint8_t *p) {
  uint32_t v = ((uint32_t)p[0] << 16) | ((uint32_t)p[1] << 8) | p[2];
  return (v & 0x800000) ? (int32_t)v - 16777216 : (int32_t)v;
}
static inline int16_t s16(const uint8_t *p) {
  uint32_t v = rd(p, 2);
  return (int16_t)(v < 32768 ? (int32_t)v : (int32_t)v - 65536);
}
uint32_t wrist_crc32(const uint8_t *bytes, size_t length);
size_t wrist_imu_restore(const uint8_t *input, size_t length, uint8_t *output,
                         size_t capacity);
#endif
