/* Replay a synthetic NBU1 hex file, one complete frame per line. */
#include "wrist_sdk.h"
#include <stdio.h>
#include <string.h>

static void emg(void *user, const wrist_emg *s, int valid, int64_t time_us) {
  (void)user; (void)valid; (void)time_us;
  printf("EMG,%u,%lu,%ld,%.8f\n", s->seq, (unsigned long)s->device_us,
         (long)s->counts[0], wrist_emg_uv(s->counts[0]));
}

static void imu(void *user, const wrist_imu *s, int valid, int64_t time_us) {
  (void)user; (void)valid; (void)time_us;
  double si[9];
  wrist_imu_si(s->axes, si);
  printf("IMU,%u,%lu,%d,%.8f,%d,%d,%d,%d\n", s->packet_seq,
         (unsigned long)s->device_us, s->axes[0], si[0],
         s->q15[0], s->q15[1], s->q15[2], s->q15[3]);
}

static int digit(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

static int replay(FILE *file) {
  wrist_context ctx = {0};
  wrist_callbacks cb = {0};
  cb.emg = emg;
  cb.imu = imu;
  uint8_t packet[1436];
  char line[2 * sizeof(packet) + 3];
  int opened = 0;
  while (fgets(line, sizeof(line), file)) {
    size_t len = strcspn(line, "\r\n");
    if ((len & 1) || len < 56 || len > 2 * sizeof(packet))
      return 1;
    for (size_t i = 0; i < len / 2; i++) {
      int hi = digit(line[2*i]), lo = digit(line[2*i+1]);
      if (hi < 0 || lo < 0) return 1;
      packet[i] = (uint8_t)(hi * 16 + lo);
    }
    if (memcmp(packet, "NBU1\1", 5) || (packet[5] != 1 && packet[5] != 2) ||
        len / 2 != 28u + packet[26] + 256u * packet[27])
      return 1;
    if (!opened && wrist_init(&ctx, packet+6, WRIST_SIDE_UNKNOWN, &cb))
      return 1;
    opened = 1;
    if (memcmp(ctx.mac, packet+6, 6) || wrist_usb_feed(&ctx, packet, len / 2, 0, 0))
      return 1;
  }
  if (!opened || ferror(file) || fflush(stdout) || ferror(stdout))
    return 1;
  fprintf(stderr, "EMG %llu / IMU %llu samples\n",
          (unsigned long long)ctx.emg_samples, (unsigned long long)ctx.imu_samples);
  return 0;
}

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "Usage: wrist_replay session-01.hex\n");
    return 2;
  }
  FILE *file = fopen(argv[1], "r");
  if (!file) {
    perror("open sample");
    return 1;
  }
  int rc = replay(file);
  fclose(file);
  if (rc) fprintf(stderr, "Replay failed. Check the hex frames and output.\n");
  return rc;
}
