/** @file wrist_sdk.h
 * @brief XJ002 腕带数据接收。每只腕带使用一份设备状态。
 * 应用负责读写连接和提供时间。同一份设备状态不能被同时调用；
 * 回调在调用SDK的线程里执行，回调内不能再次调用这份状态的SDK接口。
 */
#ifndef WRIST_SDK_H
#define WRIST_SDK_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define WRIST_SDK_VERSION "0.4.17"
#define WRIST_MAX_EMG 64
#define WRIST_MAX_IMU 24
/** @brief 函数返回码。数据包有错时不输出样本。 */
typedef enum {
  WRIST_OK = 0,
  WRIST_MORE = 1,
  WRIST_INVALID = -1,
  WRIST_CAPACITY = -2,
  WRIST_IO = -3,
  WRIST_EXPIRED = -4
} wrist_result;
/** @brief 左右手，由应用指定。 */
typedef enum {
  WRIST_SIDE_UNKNOWN = 0,
  WRIST_SIDE_LEFT = 1,
  WRIST_SIDE_RIGHT = 2
} wrist_side;

/* USB stream 10. Empty sn means no validated numeric XJ002 serial. */
typedef struct {
  char sn[12], firmware[33];
  uint8_t flags;
  int32_t battery_mv; /* -1 if unavailable */
} wrist_status;
typedef struct {
  wrist_side side;
  uint8_t hand_id; /* 3, 4, 0 or 255 */
  int hand_code;   /* 0x1c, 0x89, 0 or -1 for legacy replies */
} wrist_hand;
int wrist_parse_status(const uint8_t *body, size_t length, const uint8_t mac[6],
                       wrist_status *out);
/* Require the opcode actually requested. Never downgrade a bad v2 response. */
int wrist_parse_usb_hand(const uint8_t *body, size_t length, const uint8_t mac[6],
                         uint32_t token, int legacy, wrist_hand *out);
/* Zero-based wire column to candidate electrode number. Returns 0 on error. */
unsigned wrist_electrode(unsigned column);
double wrist_emg_uv(int32_t counts);
/* Device XYZ in m/s^2, rad/s, T. Output has the same order as axes. */
int wrist_imu_si(const int16_t axes[9], double out[9]);
/** @brief V1.68 只读身份查询的承载方式。 */
typedef enum {
  WRIST_HAND_USB, WRIST_HAND_WIFI, WRIST_HAND_BLE, WRIST_HAND_DONGLE
} wrist_hand_link;

/**
 * @brief 生成手别只读请求。BLE 直接读取身份特征，无请求负载。
 * @param out 调用方缓冲区。
 * @param cap 缓冲区容量，字节。
 * @param link 承载方式。
 * @param request_id 非零请求编号。
 * @param mac 目标地址，USB/Wi-Fi 使用 STA，Dongle 使用所选链路地址。
 * @return 写入字节数，参数无效返回 0。
 */
size_t wrist_hand_request(uint8_t *out, size_t cap, wrist_hand_link link,
                          uint32_t request_id, const uint8_t mac[6]);

/* V1.68 full code query. BLE clients read characteristic 000A instead. */
size_t wrist_hand_code_request(uint8_t *out, size_t cap, wrist_hand_link link,
                               uint32_t token, const uint8_t mac[6]);
/* Interpret the V1.68 v1/v2 body, including the Wi-Fi or Dongle token.
 * Pass the known factory address if available, not the BLE route address.
 * Caller checks the connection, peer, stream and requested body version. */
int wrist_parse_radio_hand(wrist_hand_link link, uint32_t token,
                           const uint8_t *data, size_t len,
                           const uint8_t expected_factory[6],
                           wrist_hand *out, uint8_t factory[6]);

/**
 * @brief 兼容 0.4.4 图案码。V1.68 无线请用 wrist_parse_radio_hand。USB/Dongle 输入已核对来源的 NBU1 正文。
 * @param link 承载方式。
 * @param request_id 原请求编号，BLE 忽略。
 * @param data 响应正文。Wi-Fi 传 UDP 完整报文。
 * @param len 响应长度，字节。
 * @param hand_id 输出原始 ID，0x00 未分配、0x1C 左、0x89 右、0xFF 无效。
 * @param factory_mac 可选 6 字节输出，调用方应与预期地址比较。
 * @return WRIST_OK 或 WRIST_INVALID。失败时保持输出原值。
 */
int wrist_hand_reply(wrist_hand_link link, uint32_t request_id,
                     const uint8_t *data, size_t len, uint8_t *hand_id,
                     uint8_t factory_mac[6]);

/** @brief 肌电样本。counts为腕带输出的24位有符号整数，不是电压。
 */
typedef struct {
  uint16_t seq;
  uint32_t device_us;
  int32_t counts[16];
  uint8_t status[6];
} wrist_emg;
/** @brief IMU样本，保留原始整数和每一点的时间。
 */
typedef struct {
  uint16_t packet_seq;
  uint8_t index, time_flags;
  uint32_t device_us, mag_device_us;
  int16_t axes[9], q15[4];
  uint8_t heading_unc_deg, mag_gain8;
  uint8_t battery[10], battery_length;
} wrist_imu;
/** @brief 应用提供的处理函数。收到的指针只在本次调用期间有效。
 * write负责发送数据：USB发送完整NBC1；BLE/UDP发送stream3的同步响应。
 * 返回前写完或复制全部字节。成功返回0，失败返回非0。
 * host_us和monotonic_us由应用提供，分别用于对齐图像和计算超时。
 * host_us要和图像时间来自同一个时钟；monotonic_us用于
 * 计算经过的时间，不能因系统校时而跳变。
 */
typedef struct {
  int64_t (*host_clock_us)(void *user);
  int (*write)(void *user, unsigned stream, const uint8_t *data, size_t length);
  void (*emg)(void *user, const wrist_emg *sample, int time_valid,
              int64_t host_us);
  void (*imu)(void *user, const wrist_imu *sample, int time_valid,
              int64_t host_us);
  void (*control)(void *user, unsigned stream, const uint8_t *data,
                  size_t length);
  void *user;
} wrist_callbacks;
/** @brief 保存一份尚未收完的蓝牙数据；连接变化后清空。 */
typedef struct {
  uint8_t data[904];
  size_t used, total;
  uint32_t crc;
  uint16_t seq;
  uint64_t started;
} wrist_fragment;
/** @brief 一只腕带的连接记录。结构体可直接分配，但不要原样写入文件保存。 */
typedef struct {
  uint8_t mac[6];
  wrist_side side;
  wrist_callbacks cb;
  uint8_t cdc[1436];
  size_t cdc_used;
  wrist_fragment emg_fragment, imu_fragment;
  uint8_t sync_valid, pending, have_t0;
  uint8_t sync_source; /* 0=none, 0x42=legacy, 0x43=PTP, 0x44=holdover */
  uint16_t ptp_seq;
  int64_t quality_ref, initial_offset, effective_us, high_us;
  uint64_t quality_at;
  uint8_t have_quality;
  uint16_t pending_seq;
  int64_t pending_t0, anchor_us, offset_us, last_t0;
  uint64_t sync_at, pending_at;
  uint64_t emg_samples, imu_samples, decode_errors, duplicates;
  uint64_t emg_gap_observations, imu_gap_observations;
  uint16_t last_seq[2];
  uint8_t have_seq[2];
  uint64_t recent[2][512];
  unsigned recent_used[2], recent_next[2];
} wrist_context;
/** @brief 初始化一只腕带，指定实际设备地址。
 * @param ctx 由应用分配并保存的设备状态，用sizeof(wrist_context)查看所需字节数。
 * @param mac 设备地址；USB/UDP使用STA MAC，BLE地址对应关系由
 * 应用登记。
 * @param side 应用指定的左手、右手或未指定。
 * @param callbacks 应用处理函数表，可不提供；函数由SDK直接调用。
 * @return 成功返回WRIST_OK，参数或数据有误返回WRIST_INVALID。
 */
int wrist_init(wrist_context *ctx, const uint8_t mac[6], wrist_side side,
               const wrist_callbacks *callbacks);
/** @brief 清空旧连接记录，保留设备地址、左右手和回调。
 * @param ctx 设备状态；重新连接或蓝牙连接编号epoch改变后调用。
 */
void wrist_reset(wrist_context *ctx);
/** @brief 解码一包肌电/IMU数据并调用回调，或处理时间同步数据。
 * @param ctx 这只腕带的设备状态。
 * @param stream 1=肌电，2=IMU，3=时间同步，其他编号交给control函数。
 * @param payload 一个完整数据报或USB包中的数据，不要拼接多个UDP
 * 数据报。
 * @param length 数据字节数。
 * @param host_us 接收端当前时间，微秒，需与图像时间使用同一时钟。
 * @param monotonic_us 只向前走的计时值，微秒，用来判断超时。
 * @param usb USB设为1，SDK给同步响应加NBC1包头。已核对来源的普通 Wi-Fi
 * UDP 设为0，支持 PTP 和 IMU 合并补包。BLE 通知使用 wrist_ble_feed。
 * @return 成功返回WRIST_OK，错误返回负数。
 */
int wrist_receive(wrist_context *ctx, unsigned stream, const uint8_t *payload,
                  size_t length, int64_t host_us, uint64_t monotonic_us,
                  int usb);
/** @brief 普通 Wi-Fi UDP 3335 请求，返回写入字节数，参数错误返回 0。
 * stream 1 按 EMG 点计数，最多 200 点。stream 2 按 IMU 包计数，最多 4 包。
 */
size_t wrist_wifi_nack(uint8_t *out, size_t cap, unsigned stream,
                       uint16_t first, uint16_t last);
/** @brief 仅当前普通 Wi-Fi 租约，200 Hz 实时 IMU 可选 5 或 20 点。 */
size_t wrist_wifi_imu_group(uint8_t *out, size_t cap, const uint8_t mac[6],
                            unsigned points);
/** @brief 接收任意长度的USB字节，只处理指定STA MAC的数据。
 * @param ctx 这只腕带的设备状态。
 * @param bytes 从USB串口读到的字节。
 * @param length 本次收到的字节数，SDK分批处理。
 * @param host_us 读完这批数据时记录的接收端时间，微秒。
 * @param monotonic_us 只向前走的计时值，微秒。
 * @return 成功返回WRIST_OK，错误返回负数；未收完的数据留待下次继续。
 */
int wrist_usb_feed(wrist_context *ctx, const uint8_t *bytes, size_t length,
                   int64_t host_us, uint64_t monotonic_us);
/** @brief Encode the optional authenticated BLE 0B write, without sending it.
 * @param mode 0 = configured Wi-Fi, 2 = stay in BLE, 3 = USB.
 * @return Two bytes on success, zero on invalid target or insufficient capacity.
 */
size_t wrist_ble_mode_request(uint8_t *out, size_t capacity, unsigned mode);

/** @brief 拼接蓝牙F2/F3分片，通过CRC校验后解码。
 * @param ctx 这只腕带的设备状态；断线或连接编号epoch改变后要重置。
 * @param stream 1=肌电，2=IMU，3=时间同步。
 * @param bytes 一条蓝牙通知，最多244字节。
 * @param length 本条通知的字节数。
 * @param host_us 接收端当前时间，微秒。
 * @param monotonic_us 只向前走的计时值，微秒。
 * @return 收完返回WRIST_OK，等待后续分片返回WRIST_MORE，错误返回负数。
 */
int wrist_ble_feed(wrist_context *ctx, unsigned stream, const uint8_t *bytes,
                   size_t length, int64_t host_us, uint64_t monotonic_us);
/** @brief 生成USB命令，支持发现(4)、认领与释放(7)、状态控制(10)、Dongle 身份(13)、对时(3)、
 * 补发请求NACK(5)。
 * @param out 写入结果的数组。
 * @param capacity 数组可用空间，字节。
 * @param stream 命令类型编号。
 * @param mac 目标STA MAC；只有不带数据的发现命令允许全零。
 * @param payload 命令数据，length=0时可为NULL。
 * @param length 命令数据字节数，最多1044。
 * @return 返回命令字节数；参数有误或空间不足返回0。
 */
size_t wrist_usb_command(uint8_t *out, size_t capacity, unsigned stream,
                         const uint8_t mac[6], const uint8_t *payload,
                         size_t length);
/** @brief 检查Wi-Fi发现消息是否属于指定腕带，设备IP由
 * 应用记录。
 * @param ctx 已填写目标STA MAC的设备状态。
 * @param bytes 完整的Wi-Fi发现数据报。
 * @param length 数据报长度，必须为26字节。
 * @return 匹配返回1，否则返回0；匹配后向发送方回复完整的"EMG_HOST_V1"。
 */
int wrist_wifi_discovery(const wrist_context *ctx, const uint8_t *bytes,
                         size_t length);
/** @brief 检查蓝牙INFO，确认实时R6F2和固定20点IMU配置。
 * @param bytes 完整48字节INFO。
 * @param length INFO字节数。
 * @param require_subscribed 设为非0时，还要求肌电和IMU通知都已开启。
 * @param epoch 返回连接编号epoch；编号改变后重置设备状态。
 * @return 成功返回WRIST_OK，参数或数据有误返回WRIST_INVALID。
 */
int wrist_ble_info(const uint8_t *bytes, size_t length, int require_subscribed,
                   uint32_t *epoch);
/** @brief 解码一包肌电数据。失败时保留原输出数组。
 * @param bytes R6F2包、ER v2/v3、BP1或原始v2数据。
 * @param length 完整数据字节数，最多4096。
 * @param compact 只有已通过CRC的R6F2蓝牙紧凑块才设为1。
 * @param out 写入样本的数组。
 * @param capacity 数组能放多少个样本。
 * @param count 返回实际样本数，失败时为0。
 * @return 成功返回WRIST_OK，错误返回负数；不支持ER v1。
 */
int wrist_decode_emg(const uint8_t *bytes, size_t length, int compact,
                     wrist_emg *out, size_t capacity, size_t *count);
/** @brief 解码一包IMU v6–v11数据。失败时保留原输出数组。
 * @param bytes 一个完整IMU包，不要补齐额外空字节。
 * @param length 完整数据字节数，最多909。
 * @param out 写入样本的数组。
 * @param capacity 数组能放多少个样本。
 * @param count 返回实际样本数，失败时为0。
 * @return 成功返回WRIST_OK，错误返回负数。
 */
int wrist_decode_imu(const uint8_t *bytes, size_t length, wrist_imu *out,
                     size_t capacity, size_t *count);
#ifdef __cplusplus
}
#endif
#endif
