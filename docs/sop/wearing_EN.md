# Fit and signal checks

**English** · [简体中文](wearing.md)

[Quick start](../quick-start_EN.md) · [Connections](connection_EN.md) · [Electrode map and units](../protocol/electrodes_EN.md)

## Check the marker

![Left and right wristband markers](../assets/en/wrist-side-markers.jpg)

L corresponds to ID 3 and code `0x1C`. R corresponds to ID 4 and code `0x89`. If the case and software disagree, verify the device before use.

## Position the band

![The band fits around the forearm, leaving the wrist free and the marker visible](../assets/wearing.png)

The illustration shows placement. Follow the side and orientation marks on the actual device. The marker pattern shown here is illustrative.

1. Match the side and direction labels on the module and strap. Port numbers and connection order do not identify a hand.
2. Fit the inner electrodes against bare forearm skin. Adjust the strap so it stays put as you turn your wrist. Keep the top marker visible to any external tracking camera.
3. Leave enough slack in the data cable to move without pulling the band.

## Check three movements

[Connect the band](../quick-start_EN.md), rest, grip gently and release, then rotate your wrist slowly.

![Check both sample counts at rest, EMG while gripping and IMU during rotation](../assets/en/signal-check.svg)

These traces illustrate what to observe. If IMU readings change normally but several EMG channels look unusual, check electrode contact and strap position and repeat the test.

CH1–CH16 describe data order. Use the electrode map for your hardware revision to find physical locations.
