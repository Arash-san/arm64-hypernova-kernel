# Lenovo Idea Tab Pro · benchmark record

**One TB373FU, three configurations.** Each bold number is the median of three runs. The smaller line gives the minimum and maximum. ↓ favors smaller values and ↑ favors larger ones.

The two sequential I/O rows use [historical code](profiles/BUILDS.md#data-checks) that did not verify byte counts or sync completion.

[Methods and limitations](METHODS.md) · [Kernel experiments](HISTORY.md) · [Offline comparison](cross-os-benchmark-v0-v9-android.html)

Linux v0 is the original Omarchy port. Hypernova v9.1 is the tuned Omarchy build. The [experiment numbers](HISTORY.md#build-labels) are separate from the Linux version and the local build number after `#`. The [three Linux profiles](profiles/README.md) were tested in a separate session.

| System | Kernel | I/O path | Power at start |
| --- | --- | --- | --- |
| [Linux v0](cross-os-omarchy-v0-build10.json) | 7.2.12 #10 | Btrfs | Unrecorded |
| [Android 16](cross-os-android.json) | 6.1.138 · ZUI 17.5 | F2FS | Charging at 24% |
| [Hypernova v9.1](cross-os-omarchy-v9.1-hypernova.json) | 7.2.12 #7 | Btrfs | Unrecorded |

## CPU and memory

![First writes with default memory policy and with huge pages discouraged](../assets/first-touch.png)

| Test | Linux v0 | Android 16 | Hypernova |
| --- | ---: | ---: | ---: |
| getpid (ns ↓) | **187.66**<br>176.21–229.1 | **142.86**<br>134.05–246.51 | **116.45**<br>112.61–121.83 |
| First touch · default (ns/4 KiB ↓) | **957.53**<br>910.36–1,136.25 | **808.72**<br>758.68–1,468.84 | **116.43**<br>114.73–118.24 |
| First touch · NOHUGEPAGE (ns/4 KiB ↓) | **952.23**<br>908–1,092.01 | **842.28**<br>741.17–1,632.88 | **732.21**<br>705.78–740.88 |
| Pipe round trip (µs ↓) | **19.51**<br>8.28–32.08 | **7.21**<br>6.38–9.9 | **8.05**<br>8.03–8.25 |
| Futex round trip (µs ↓) | **18.74**<br>10.64–29.88 | **33.66**<br>11.7–117.8 | **7.84**<br>7.84–10.19 |
| Fork, exit and wait (µs ↓) | **1,467.27**<br>324.6–1,889.27 | **907.92**<br>470.72–1,052.37 | **251.78**<br>105.93–254.32 |
| Memory copy (MiB/s ↑) | **6,091.78**<br>5,283.97–7,132.2 | **13,924.37**<br>9,947.6–15,932.72 | **17,508.88**<br>17,320.2–17,552.03 |

## Timer behavior

![Wake-up delay and aggregate counts over one millisecond late](../assets/wake-ups.png)

| Test | Linux v0 | Android 16 | Hypernova |
| --- | ---: | ---: | ---: |
| Wake delay · p50 (µs ↓) | **73.57**<br>53.66–99.58 | **136.98**<br>91.95–166.98 | **251.32**<br>250.55–257.7 |
| Wake delay · p95 (µs ↓) | **1,041.66**<br>396.28–2,756.11 | **496.24**<br>269.3–701.54 | **569.07**<br>509.78–730.32 |
| Wake delay · p99 (µs ↓) | **6,831.41**<br>632.07–7,314.53 | **1,743.68**<br>999.46–1,769.06 | **672.79**<br>589.2–859.15 |
| Wake delay · maximum (µs ↓) | **10,762.55**<br>2,737.23–14,446.75 | **4,694.56**<br>1,842.98–5,680.84 | **861.52**<br>603.94–888.87 |
| Wake-ups over 1 ms late (per 240 ↓) | **13**<br>1–31 | **4**<br>3–4 | **0**<br>0–0 |

## Storage

![One-thread random reads and synchronous writes favor different systems](../assets/storage.png)

| Test | Linux v0 | Android 16 | Hypernova |
| --- | ---: | ---: | ---: |
| Sequential read (MiB/s ↑) | **623.9**<br>613.71–1,299.65 | **1,896.6**<br>1,014.21–2,593.34 | **1,661**<br>1,617.51–1,680.03 |
| Sequential write (MiB/s ↑) | **803.74**<br>505.4–1,126.75 | **1,258.56**<br>941.51–1,261.91 | **1,624.01**<br>1,562.21–1,643.26 |
| 4 KiB read · 1 thread (IOPS ↑) | **5,252.5**<br>5,163.2–13,397.4 | **3,310.8**<br>2,535.2–9,240 | **14,961.2**<br>13,220.3–16,194.7 |
| 4 KiB read · 8 threads (IOPS ↑) | **35,656.6**<br>28,001.5–85,804 | **72,566.6**<br>60,766.7–86,291 | **94,107.4**<br>93,769.6–95,278.8 |
| 4 KiB sync write · 1 thread (IOPS ↑) | **316**<br>313.7–486.6 | **20,372.7**<br>8,808.2–28,269 | **1,324**<br>1,315.6–1,463 |
| 4 KiB sync write · 8 threads (IOPS ↑) | **1,092.1**<br>990.1–1,751.7 | **1,407**<br>1,234.4–19,945 | **5,676.2**<br>5,532–6,307.6 |

## Chrome

![Three heavy WebGL runs in test order](../assets/webgl.png)

The [Android runner log](android-webgl.log) preserves FPS for both phases. The [Hypernova export](chrome-bench-omarchy-v9.1.json) also includes frame times and Speedometer. The v0 run timed out. Android could not load Speedometer.

| Test | Android 16 | Hypernova |
| --- | ---: | ---: |
| Smooth rAF · FPS ↑ | **59.84**<br>59.73–60.02 | **119.33**<br>119.01–119.34 |
| Heavy WebGL · FPS ↑ | **43.03**<br>26.1–43.49 | **34.47**<br>32.47–35.87 |
| Speedometer 3.1 ↑ | Unavailable | **13.5**<br>13.3–13.7 |

## Temperature and sleep

Start → end readings in °C for each C run. These sample the hottest available CPU or DSU zone at two points. Android returned no readable temperatures.

| System | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Linux v0 | 53.7 → 70.6 | 55.5 → 88.6 | 89.2 → 87.7 |
| Hypernova | 68.3 → 57.2 | 47.6 → 55.6 | 47.4 → 58.3 |

The [sleep log](sleep-meter.log) records 80 mAh over 9,647 s with the battery discharging at both ends. This gives **29.9 mA** on Hypernova for that interval. The [two unplugged Android runs](battery/README.md) recorded screen-off time, but their charge counters stayed flat. The [earlier attempt](android-standby-excluded.json) included USB charging. We report no Android standby current or battery-life ranking. [Read the measurement limits](METHODS.md#standby-measurement).

Rebuild this report with `python3 scripts/report.py` from the repository root.
