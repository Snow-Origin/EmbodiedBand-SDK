# Header uses ROS receipt time. All row arrays have N elements unless specified.
std_msgs/Header header
uint16 first_seq
bool gap_before
uint32[] device_time_us
uint64[] host_time_us  # Empty without a valid clock estimate
string sync_source  # invalid, legacy, ptp or ptp_holdover
int32 sync_rtt_us      # -1 when unavailable
uint8[16] electrode_ids  # Candidate S indices for CH1..CH16
string[] status_hex
int32[] codes  # N x 16, row-major, signed 24-bit range
