# Header uses ROS receipt time. Each packet has one sequence number.
std_msgs/Header header
uint16 seq
bool gap_before
uint32[] device_time_us
uint64[] host_time_us  # Empty without a valid clock estimate
string sync_source  # invalid, legacy, ptp or ptp_holdover
int32 sync_rtt_us      # -1 when unavailable
uint32[] mag_time_us
uint8[] time_flags
int16[] codes  # N x 9, row-major, accel XYZ, gyro XYZ, magnetic XYZ
