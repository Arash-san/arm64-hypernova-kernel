# Android battery measurements

[Main results](../README.md) · [Device and kernel](android.json) · [Test conditions](../METHODS.md#standby-measurement)

Two sessions on the same Lenovo Idea Tab Pro each captured one minute of USB charging followed by an unplugged screen-off interval. We measured the current at the battery. The laptop port also powers the running tablet, so the port's output can differ from the battery reading.

![Battery current on USB and the share of screen-off time spent suspended during each unplugged interval](../../assets/android-battery.png)

## With USB connected

Each row summarizes 13 samples about five seconds apart. We used the Android `battery_mm8013` gauge and divided `current_now` in µA by 1,000. Negative samples mean the battery was supplying current at that instant even though USB was connected.

| USB samples | Duration | Median current | Observed range | Median battery voltage |
| --- | ---: | ---: | ---: | ---: |
| [Pilot](pilot-usb.jsonl) | 60.065 s | 1,974 mA | 1,565 to 1,991 mA | 3,773 mV |
| [Longer run](hour-usb.jsonl) | 60.113 s | 1,739 mA | -718 to 1,977 mA | 3,781 mV |

## Unplugged standby

The on-device logger captured both endpoints with all power inputs off. Android reported the full interval on battery. We subtracted screen-off uptime from screen-off elapsed time using the [BatteryStats battery fields](https://developer.android.com/tools/dumpsys) and divided by screen-off time to estimate the suspended fraction.

| Endpoint logs | On battery | Screen off | Awake with screen off | Suspended | Charge at both ends |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Pilot](pilot-standby.txt) | 655.946 s | 654.321 s | 286.493 s | 56.2% | 13% · 1,326 mAh |
| [Longer run](hour-standby.txt) | 3,675.912 s | 3,674.371 s | 84.442 s | 97.7% | 14% · 1,428 mAh |

In these recordings the charge counter tracked the displayed percentage in steps of 102 mAh. Neither interval crossed a step. **Android standby drain remains unmeasured.** The [longer trace](hour-trace.csv) has 26 samples, with gaps up to 222.2 seconds while the logger could not run. Averaging the available current samples would overrepresent awake periods.

In a separate [Hypernova suspend observation](../sleep-meter.log), the gauge recorded 80 mAh over 9,647 seconds, or 29.9 mA. That entire change is smaller than one observed Android step. Comparing the systems would require a finer charge measurement or multiple matched intervals long enough to cross several steps.

The [earlier attempt](../android-standby-excluded.json) sampled across USB connection changes and remains excluded. The two captures here are independent of the CPU, storage and WebGL performance tests.
