# Button, LEDs and vibration

**English** · [简体中文](buttons-leds.md)

[Quick start](../quick-start_EN.md) · [Connections](connection_EN.md) · [Charging](charging_EN.md)

First check USB power and whether the band is on. Then check the color and flash pattern. See [compatibility](../compatibility_EN.md) for the reference build.

## Buttons and mode switching

Double-click to cycle through **wired USB → BLE → regular Wi-Fi → wired USB**. The change lasts for this power session only. Cold starts restore the saved mode. Stop recording and disconnect before switching. Wait for each restart.

![Double-click to cycle from wired to BLE to Wi-Fi and back](../assets/en/mode-cycle.svg)

The illustration shows fast flashes on earlier firmware while waiting to connect. See [LED status](#led-status) for the new design.

| Button action | Result |
| --- | --- |
| Hold for about 1 s while off or charging | Release to start in the current mode. Check the LED. |
| Single click while on | No action |
| Double-click while on | Wired → BLE → regular Wi-Fi → wired. The band restarts and vibrates once on successful mode change. Reconnect. |
| Hold for about 1.5 s on battery | Slow white flashes. Release now to cancel shutdown. |
| Keep holding to about 3 s on battery | Release as soon as the LED goes out to shut down. |
| Try to shut down while plugged in | Three orange flashes. Disconnect the session and unplug first. |

## LED status

While waiting, USB uses yellow, BLE uses blue and Wi-Fi uses white. Fast flashes in the table refer to earlier firmware. The planned two-second breathing cycle awaits hardware verification. Steady green indicates streaming.

| State | LED | What to check |
| --- | --- | --- |
| Waiting to connect | Fast yellow | Wired. Select the band port. |
| Advertising | Fast blue | BLE |
| Joining or waiting on Wi-Fi | Fast white | Network connectivity |
| Just connected on battery | Brief steady white | Sample counts should start rising. |
| Sending data | Steady green | Verify both counts. Start recording separately. |
| Connected and idle on USB | Alternating green for about 1.5 s and white for about 0.5 s | Stream status |
| Connected and idle on battery | Steady green or yellow | Battery range |
| Charging while off | Slow green or steady green | Charging or full indication, respectively |
| Low battery | Slow red | Save and charge. Three slow flashes may precede shutdown. |
| Power control fault | Brief fast red flashes | Contact support if repeated. |

A short vibration can also indicate a successful connection. Wired and regular Wi-Fi sessions signal a client claim, while BLE signals connection. Plugging in alone does not trigger it. Always check the sample counters.
