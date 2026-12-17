/* Cross-platform USB capture with verified identity. Legacy UDP requires explicit metadata. */
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#else
#ifndef __APPLE__
#include <sys/random.h>
#endif
#include <arpa/inet.h>
#include <poll.h>
#include <sys/socket.h>
#include <termios.h>
#include <unistd.h>
#endif
#include "wrist_sdk.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
  int fd, usb, ready, have_status, have_hand, fallback, failed;
  uint8_t mac[6];
  uint32_t token;
  wrist_status status;
  wrist_hand hand;
  char masked[12];
  uint64_t emitted_emg, emitted_imu, last_emg, last_imu;
  const char *identity, *side;
#ifdef _WIN32
  HANDLE serial;
#else
  struct sockaddr_in sync_peer;
#endif
} platform;
static volatile sig_atomic_t running = 1;
static void stop(int sig) {
  (void)sig;
  running = 0;
}
#ifdef _WIN32
enum { REALTIME_US, MONOTONIC_US };
static uint64_t clock_us(int id) {
  if (id == MONOTONIC_US) {
    LARGE_INTEGER ticks, freq;
    QueryPerformanceCounter(&ticks);
    QueryPerformanceFrequency(&freq);
    return ticks.QuadPart / freq.QuadPart * 1000000 +
           ticks.QuadPart % freq.QuadPart * 1000000 / freq.QuadPart;
  }
  FILETIME time;
  ULARGE_INTEGER stamp;
  GetSystemTimePreciseAsFileTime(&time);
  stamp.LowPart = time.dwLowDateTime;
  stamp.HighPart = time.dwHighDateTime;
  return stamp.QuadPart / 10 - UINT64_C(11644473600000000);
}
#else
#define REALTIME_US CLOCK_REALTIME
#define MONOTONIC_US CLOCK_MONOTONIC
static uint64_t clock_us(clockid_t id) {
  struct timespec t;
  if (clock_gettime(id, &t))
    return 0;
  return (uint64_t)t.tv_sec * 1000000 + (uint64_t)t.tv_nsec / 1000;
}
#endif
static int64_t host_clock(void *user) {
  (void)user;
  return (int64_t)clock_us(REALTIME_US);
}
static int send_bytes(void *user, unsigned stream, const uint8_t *p, size_t n) {
  platform *s = user;
  (void)stream;
#ifdef _WIN32
  DWORD written = 0;
  return WriteFile(s->serial, p, (DWORD)n, &written, NULL) && written == n ? 0 : -1;
#else
  if (!s->usb)
    return sendto(s->fd, p, n, 0, (struct sockaddr *)&s->sync_peer,
                  sizeof(s->sync_peer)) == (ssize_t)n
               ? 0
               : -1;
  uint64_t until = clock_us(MONOTONIC_US) + 1000000;
  size_t done = 0;
  while (done < n) {
    ssize_t k = write(s->fd, p + done, n - done);
    if (k > 0) {
      done += (size_t)k;
      continue;
    }
    if (k < 0 && errno != EINTR && errno != EAGAIN)
      return -1;
    if (clock_us(MONOTONIC_US) > until)
      return -1;
    struct pollfd fd = {s->fd, POLLOUT, 0};
    if (poll(&fd, 1, 20) < 0 && errno != EINTR)
      return -1;
  }
  return done == n ? 0 : -1;
#endif
}
static void on_emg(void *user, const wrist_emg *s, int valid, int64_t host) {
  platform *p = user;
  if (p->usb && !p->ready)
    return;
  printf("emg,%s,%s,%u,%u,%d,%lld", p->identity, p->side, s->seq, s->device_us,
         valid, (long long)host);
  for (unsigned i = 0; i < 16; i++)
    printf(",%d", s->counts[i]);
  printf(",%02x%02x%02x%02x%02x%02x\n", s->status[0], s->status[1],
         s->status[2], s->status[3], s->status[4], s->status[5]);
  p->emitted_emg++;
  p->last_emg = clock_us(MONOTONIC_US);
}
static void on_imu(void *user, const wrist_imu *s, int valid, int64_t host) {
  platform *p = user;
  if (p->usb && !p->ready)
    return;
  printf("imu,%s,%s,%u,%u,%u,%d,%lld", p->identity, p->side, s->packet_seq,
         s->index, s->device_us, valid, (long long)host);
  for (unsigned i = 0; i < 9; i++)
    printf(",%d", s->axes[i]);
  for (unsigned i = 0; i < 4; i++)
    printf(",%d", s->q15[i]);
  printf(",%u,%u\n", s->mag_device_us, s->time_flags);
  p->emitted_imu++;
  p->last_imu = clock_us(MONOTONIC_US);
}
static void control(void *user, unsigned stream, const uint8_t *p, size_t n) {
  platform *s = user;
  if (stream != 10 || n < 2 || p[0] != 1)
    return;
  if (p[1] == 1) {
    if (wrist_parse_status(p, n, s->mac, &s->status))
      s->failed = 1;
    else
      s->have_status = 1;
  } else if (p[1] == 15 || (p[1] == 13 && s->fallback)) {
    uint8_t token[4];
    for (unsigned i = 0; i < 4; i++)
      token[i] = (uint8_t)(s->token >> (8*i));
    if (n < 6 || memcmp(p + 2, token, 4))
      return;
    wrist_hand hand;
    if (wrist_parse_usb_hand(p, n, s->mac, s->token, p[1] == 13, &hand) ||
        (s->have_hand && s->hand.hand_id != hand.hand_id))
      s->failed = 1;
    else {
      s->hand = hand;
      s->have_hand = 1;
    }
  }
}
static int mac_parse(const char *s, uint8_t mac[6]) {
  if (strlen(s) != 12)
    return 0;
  for (unsigned i = 0; i < 6; i++) {
    char pair[3] = {s[2 * i], s[2 * i + 1], 0};
    char *end;
    unsigned long v = strtoul(pair, &end, 16);
    if (*end || v > 255)
      return 0;
    mac[i] = (uint8_t)v;
  }
  return 1;
}
static int command(platform *p, unsigned stream, const uint8_t *data, size_t len) {
  uint8_t bytes[64];
  size_t n = wrist_usb_command(bytes, sizeof(bytes), stream, p->mac, data, len);
  return n ? send_bytes(p, stream, bytes, n) : -1;
}

/* Return bytes, zero on timeout, or -1 on disconnect. */
static int receive_usb(platform *p, uint8_t *buf, size_t capacity) {
#ifdef _WIN32
  DWORD got = 0;
  return ReadFile(p->serial, buf, (DWORD)capacity, &got, NULL) ? (int)got : -1;
#else
  struct pollfd fd = {p->fd, POLLIN, 0};
  int rc = poll(&fd, 1, 50);
  if (rc < 0 && errno == EINTR) return 0;
  if (rc < 0 || (fd.revents & (POLLERR|POLLHUP|POLLNVAL))) return -1;
  if (!(fd.revents & POLLIN)) return 0;
  ssize_t n = read(p->fd, buf, capacity);
  if (n < 0 && (errno == EAGAIN || errno == EINTR)) return 0;
  return n > 0 ? (int)n : -1;
#endif
}

/* Until the route is known, only accept the 64-byte diagnostic response. */
static int probe(platform *p) {
  uint8_t window[92];
  size_t used = 0;
  uint64_t until = clock_us(MONOTONIC_US) + 3000000, next = 0;
  while (running && clock_us(MONOTONIC_US) < until) {
    uint64_t now = clock_us(MONOTONIC_US);
    if (now >= next) {
      if (command(p, 4, NULL, 0))
        return 1;
      next = now + 500000;
    }
    uint8_t buf[4096];
    int n = receive_usb(p, buf, sizeof(buf));
    if (n < 0) return 1;
    for (int i = 0; i < n; i++) {
      window[used++] = buf[i];
      if (used != sizeof(window))
        continue;
      if (!memcmp(window, "NBU1\1\4", 6) && window[26] == 64 &&
          window[27] == 0 && window[28] == 1 && window[29] == 1) {
        memcpy(p->mac, window+6, 6);
        return 0;
      }
      memmove(window, window + 1, --used);
    }
  }
  return 1;
}

static int capture_usb(const char *path, wrist_context *ctx, platform *p,
                       const wrist_callbacks *cb, long seconds,
                       const uint8_t *expected_mac, const char *expected_sn,
                       wrist_side expected_side) {
#ifdef _WIN32
  char device[24];
  if (_strnicmp(path, "COM", 3) || !path[3] || strlen(path) > 8 ||
      strspn(path + 3, "0123456789") != strlen(path + 3)) return 1;
  snprintf(device, sizeof(device), "\\\\.\\%s", path);
  p->serial = CreateFileA(device, GENERIC_READ | GENERIC_WRITE, 0, NULL,
                          OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
  DCB dcb = {0};
  dcb.DCBlength = sizeof(dcb);
  COMMTIMEOUTS t = {MAXDWORD, MAXDWORD, 50, 0, 1000};
  if (p->serial == INVALID_HANDLE_VALUE || !GetCommState(p->serial, &dcb)) return 1;
  dcb.BaudRate = CBR_115200;
  dcb.ByteSize = 8;
  dcb.Parity = NOPARITY;
  dcb.StopBits = ONESTOPBIT;
  dcb.fBinary = TRUE;
  dcb.fParity = dcb.fOutxCtsFlow = dcb.fOutxDsrFlow = FALSE;
  dcb.fOutX = dcb.fInX = dcb.fDsrSensitivity = dcb.fAbortOnError = FALSE;
  dcb.fDtrControl = DTR_CONTROL_ENABLE;
  dcb.fRtsControl = RTS_CONTROL_ENABLE;
  if (!SetCommState(p->serial, &dcb) || !SetCommTimeouts(p->serial, &t)) return 1;
#else
  struct termios tty;
  p->fd = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK);
  if (p->fd < 0 || tcgetattr(p->fd, &tty)) {
    perror("open USB serial");
    return 1;
  }
  cfmakeraw(&tty);
  tty.c_cflag |= CLOCAL | CREAD;
  tty.c_cflag &= ~(HUPCL | CRTSCTS);
  cfsetispeed(&tty, B115200);
  cfsetospeed(&tty, B115200);
  if (tcsetattr(p->fd, TCSANOW, &tty)) return 1;
#endif
  if (probe(p) ||
      (expected_mac && memcmp(p->mac, expected_mac, 6)) ||
      wrist_init(ctx, p->mac, WRIST_SIDE_UNKNOWN, cb)) {
    fprintf(stderr, "No matching wired wristband\n");
    return 1;
  }
#if defined(_WIN32)
  if (BCryptGenRandom(NULL, (PUCHAR)&p->token, sizeof(p->token), BCRYPT_USE_SYSTEM_PREFERRED_RNG))
    return 1;
#elif defined(__APPLE__)
  arc4random_buf(&p->token, sizeof(p->token));
#else
  if (getrandom(&p->token, sizeof(p->token), 0) != sizeof(p->token))
    return 1;
#endif
  if (!p->token)
    p->token = 1;
  uint8_t request[20];
  size_t n = wrist_hand_request(request, sizeof(request), WRIST_HAND_USB, p->token, p->mac);
  const uint8_t status[] = {1,1}, release[] = {1,2};
  if (!n || command(p, 10, status, 2) || send_bytes(p, 10, request, n))
    return 1;
  uint64_t start = clock_us(MONOTONIC_US), until = start + 2500000, renew = 0;
  int result = 1;
  while (running && clock_us(MONOTONIC_US) < until) {
    uint8_t buf[4096];
    int count = receive_usb(p, buf, sizeof(buf));
    uint64_t now = clock_us(MONOTONIC_US);
    if (count < 0 || (count && wrist_usb_feed(ctx, buf, (size_t)count, host_clock(NULL), now) == WRIST_IO))
      goto cleanup;
    if (p->failed)
      goto cleanup;
    if (!p->have_hand && !p->fallback && now - start >= 650000) {
      request[15] = 13;
      p->fallback = 1;
      if (send_bytes(p, 10, request, n))
        goto cleanup;
    }
    if (!p->ready && p->have_hand && p->have_status) {
      size_t len = strlen(p->status.sn);
      if (!len || (expected_sn && strcmp(p->status.sn, expected_sn)) ||
          p->hand.side == WRIST_SIDE_UNKNOWN ||
          (expected_side && expected_side != p->hand.side))
        goto cleanup;
      ctx->side = p->hand.side;
      wrist_reset(ctx);
      p->side = ctx->side == WRIST_SIDE_LEFT ? "left" : "right";
      memset(p->masked, '*', len-4);
      memcpy(p->masked+len-4, p->status.sn+len-4, 5);
      p->identity = p->masked;
      fprintf(stderr, "SN=%s side=%s ID=%u firmware=%s ", p->identity, p->side,
              p->hand.hand_id, p->status.firmware);
      if (p->hand.hand_code < 0)
        fprintf(stderr, "legacy\n");
      else
        fprintf(stderr, "code=0x%02X\n", p->hand.hand_code);
      if (command(p, 7, status, 2))
        goto cleanup;
      p->ready = 1;
      p->last_emg = p->last_imu = now;
      until = now + (uint64_t)seconds * 1000000;
      renew = now + 4000000;
    }
    if (p->ready && (now >= p->last_emg + 3000000 || now >= p->last_imu + 3000000)) {
      fprintf(stderr, "No %s samples for 3 seconds\n",
              now >= p->last_emg + 3000000 ? "EMG" : "IMU");
      goto cleanup;
    }
    if (p->ready && now >= renew) {
      if (command(p, 4, NULL, 0))
        goto cleanup;
      renew = now + 4000000;
    }
  }
  result = p->ready ? 0 : 1;
cleanup:
  if (p->ready && command(p, 7, release, 2))
    result = 1;
  if (result)
    fprintf(stderr, "USB session failed. Check serial number, side, firmware and cable.\n");
  return result;
}
#ifndef _WIN32
static int capture_udp(wrist_context *ctx, platform *p, uint64_t deadline) {
  int ports[4] = {3399, 3333, 3334, 3340};
  struct pollfd fds[4];
  memset(fds, 0, sizeof(fds));
  for (unsigned i = 0; i < 4; i++)
    fds[i].fd = -1;
  int result = 1;
  struct in_addr owner;
  memset(&owner, 0, sizeof(owner));
  uint64_t leased = 0;
  for (unsigned i = 0; i < 4; i++) {
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0)
      goto cleanup;
    fds[i].fd = fd;
    fds[i].events = POLLIN;
    struct sockaddr_in bind_addr;
    memset(&bind_addr, 0, sizeof(bind_addr));
    bind_addr.sin_family = AF_INET;
    bind_addr.sin_port = htons((uint16_t)ports[i]);
    bind_addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(fd, (struct sockaddr *)&bind_addr, sizeof(bind_addr)) < 0) {
      perror("bind UDP");
      goto cleanup;
    }
  }
  while (running && clock_us(MONOTONIC_US) < deadline) {
    int rc = poll(fds, 4, 100);
    if (rc < 0) {
      if (errno == EINTR)
        continue;
      goto cleanup;
    }
    for (unsigned i = 0; i < 4; i++)
      if (fds[i].revents & POLLIN) {
        uint8_t bytes[4097];
        struct sockaddr_in peer;
        socklen_t size = sizeof(peer);
        ssize_t n = recvfrom(fds[i].fd, bytes, sizeof(bytes), 0,
                             (struct sockaddr *)&peer, &size);
        if (n <= 0 || n > 4096)
          continue;
        uint64_t now = clock_us(MONOTONIC_US);
        int64_t host = host_clock(NULL);
        if (i == 0) {
          if (!wrist_wifi_discovery(ctx, bytes, (size_t)n))
            continue;
          if (peer.sin_addr.s_addr != owner.s_addr || now - leased > 6000000) {
            wrist_reset(ctx);
            p->emitted_emg = p->emitted_imu = 0;
            owner = peer.sin_addr;
          }
          leased = now;
          (void)sendto(fds[i].fd, "EMG_HOST_V1", 11, 0,
                       (struct sockaddr *)&peer, size);
        } else if (peer.sin_addr.s_addr == owner.s_addr &&
                   now - leased <= 6000000) {
          if (i == 3) {
            p->fd = fds[i].fd;
            p->sync_peer = peer;
          }
          (void)wrist_receive(ctx, i == 3 ? 3 : i, bytes, (size_t)n, host, now,
                              0);
        }
      }
  }
  result = 0;
cleanup:
  for (unsigned i = 0; i < 4; i++)
    if (fds[i].fd >= 0)
      close(fds[i].fd);
  p->fd = -1;
  return result;
}
#endif
/* Check the factory SN before opening the serial port. */
static int valid_sn(const char *sn) {
  if (strlen(sn) != 11 || strncmp(sn, "02", 2) != 0)
    return 0;
  for (size_t i = 0; i < 11; ++i)
    if (sn[i] < '0' || sn[i] > '9')
      return 0;
  const int week = (sn[4] - '0') * 10 + (sn[5] - '0');
  return week >= 1 && week <= 53 && memcmp(sn + 6, "00000", 5) != 0;
}

int main(int argc, char **argv) {
  int usb = argc >= 2 && !strcmp(argv[1], "usb");
#ifdef _WIN32
  if (!usb) {
    fprintf(stderr, "Windows C capture supports USB only. Use Python for Wi-Fi.\n");
    return 2;
  }
#endif
  int compat = argc == 7;
  if ((!compat && (!usb || argc < 3 || argc > 5)) ||
      (compat && !usb && strcmp(argv[1], "wifi"))) {
    fprintf(stderr, "Usage: wrist_capture usb PORT [SECONDS [left|right]]\n");
    return 2;
  }
  uint8_t mac[6] = {0};
  if (compat && (!valid_sn(argv[6]) || !mac_parse(argv[3], mac)))
    return 2;
  const char *duration = compat ? argv[4] : argc >= 4 ? argv[3] : "10";
  char *end = NULL;
  long seconds = strtol(duration, &end, 10);
  if (seconds <= 0 || seconds > 86400 || *end)
    return 2;
  const char *label = compat ? argv[5] : argc == 5 ? argv[4] : NULL;
  wrist_side side = WRIST_SIDE_UNKNOWN;
  if (label) {
    if (!strcmp(label, "left"))
      side = WRIST_SIDE_LEFT;
    else if (!strcmp(label, "right"))
      side = WRIST_SIDE_RIGHT;
    else
      return 2;
  }
  platform p = {0};
  p.fd = -1;
  p.usb = usb;
  p.side = label;
  if (!usb) {
    snprintf(p.masked, sizeof(p.masked), "*******%s", argv[6]+7);
    p.identity = p.masked;
  }
  wrist_callbacks cb;
  memset(&cb, 0, sizeof(cb));
  cb.host_clock_us = host_clock;
  cb.write = send_bytes;
  cb.emg = on_emg;
  cb.imu = on_imu;
  cb.control = control;
  cb.user = &p;
  wrist_context ctx = {0};
  if (!usb && wrist_init(&ctx, mac, side, &cb))
    return 2;
  signal(SIGINT, stop);
  signal(SIGTERM, stop);
  setvbuf(stdout, NULL, _IOFBF, 1024 * 1024);
  int result = 1;
  if (usb)
    result = capture_usb(argv[2], &ctx, &p, &cb, seconds,
                         compat ? mac : NULL, compat ? argv[6] : NULL, side);
#ifdef _WIN32
  if (p.serial && p.serial != INVALID_HANDLE_VALUE) CloseHandle(p.serial);
#else
  else
    result = capture_udp(&ctx, &p, clock_us(MONOTONIC_US) + (uint64_t)seconds * 1000000);
  if (p.fd >= 0) close(p.fd);
#endif
  fprintf(
      stderr,
      "emg=%llu imu=%llu errors=%llu duplicates=%llu "
      "gap_observations=%llu/%llu\n",
      (unsigned long long)ctx.emg_samples, (unsigned long long)ctx.imu_samples,
      (unsigned long long)ctx.decode_errors, (unsigned long long)ctx.duplicates,
      (unsigned long long)ctx.emg_gap_observations,
      (unsigned long long)ctx.imu_gap_observations);
  if (fflush(stdout) || ferror(stdout)) {
    fprintf(stderr, "CSV output failed\n");
    return 1;
  }
  if (!p.emitted_emg || !p.emitted_imu) {
    fprintf(stderr, "No complete dual-stream capture in final session\n");
    return 1;
  }
  return result;
}
