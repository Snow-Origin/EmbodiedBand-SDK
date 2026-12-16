std_msgs/Header header
string source   # usb, ble, wifi, ble_dongle, esp_now or replay
string hand     # device-reported, unknown for replay
string firmware
int32 battery_mv  # -1 when unavailable
float32 battery_percent  # -1 when unavailable
bool complete
uint64 rejected
uint64 emg_samples
uint64 imu_samples
uint64 emg_gaps
uint64 imu_gaps
uint64 emg_aligned
uint64 imu_aligned
string emg_state
string imu_state
