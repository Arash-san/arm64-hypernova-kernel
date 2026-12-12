# Three Omarchy kernels on one Lenovo Idea Tab Pro

[Project overview](../../README.md) · [How the builds differ](BUILDS.md) · [Inspect each run offline](compare.html) · [Test conditions](conditions.json)

**Hypernova recorded the best median on 18 of 22 reported performance metrics.** All three builds booted on the same TB373FU and ran the same Omarchy installation. We applied selected Arch Linux ARM and Debian 13 backports settings to the same Linux 7.2.12 source with Lenovo drivers. The stock distribution kernels lack a required storage driver for this port.

Two historical sequential I/O measurements lack complete byte counts. [Excluding them](BUILDS.md#data-checks), Hypernova led on 17 of 20 metrics.

[![All 22 metrics. Hypernova led on 18, the Debian profile led three storage rows and the Arch profile led first writes with huge pages discouraged.](../../assets/kernel-profiles.png)](../../assets/kernel-profiles.png)

[Open the full-size chart](../../assets/kernel-profiles.png) · [Jump to the measured ranges](#timer)

The **margin** compares Hypernova with the better of the Arch and Debian medians in each row. For throughput, we report the percentage increase. For delays and late wake-ups, we report the percentage reduction. A negative number means the other profile led. The 100% reduction in late wake-ups reflects a drop from one to zero per 240 deadlines at the median.

## Best medians by category

Each performance row counts once. We compare the middle of three runs per build, favoring lower delays (↓) or higher throughput (↑). Ties give no build a lead. We use the 18 native performance metrics and two measures per WebGL phase, throughput and 99th-percentile timing. Temperature, extra browser diagnostics and the totals over 720 wake-ups are excluded.

| Category | Metrics | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: | ---: |
| [Timer](#timer) | 5 | 0 | 0 | 5 |
| [CPU and memory](#cpu-and-memory) | 7 | 1 | 0 | 6 |
| [Storage](#storage) | 6 | 0 | 3 | 3 |
| [WebGL](#webgl) | 4 | 0 | 0 | 4 |
| **Total** | 22 | **1** | **3** | **18** |

On **11 of the 22 metrics**, every Hypernova run beat all six observations from the other builds. The ranges below show where smaller differences could be lost in run-to-run variation.

The **Arch profile** was fastest on the first write to fresh memory when the program asked Linux to avoid huge pages. The **Debian profile** led sequential writes and both 4 KiB random read tests. Several storage ranges overlap.

Five rows describe one timer workload, and four describe two WebGL phases. The count gives each row equal weight, regardless of the size of the difference. It cannot tell you how much faster an application will run. Each build ran on a single boot. Temperature, battery state and adaptive refresh varied, and Hypernova disabled some hardening features enabled in both other builds.

In the detailed tables, the top number is the median and the line below is the observed range. **Bold** marks the best median in each row.

## Delays over one millisecond

Four busy threads ran alongside a timer set to wake 120 times per second. Each run had 240 deadlines. The totals below add the three runs. The p99 further down is the median of the three within-run percentiles. This workload measures scheduled wake-ups, without a display or touch input.

| Build | Run 1 | Run 2 | Run 3 | Total over 1 ms |
| --- | ---: | ---: | ---: | ---: |
| Arch profile | 5 | 2 | 0 | 7 / 720 |
| Debian profile | 1 | 2 | 0 | 3 / 720 |
| Hypernova | 0 | 0 | 0 | 0 / 720 |

## Timer

| Measurement | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: |
| Wake delay · p50 (µs ↓) | 335.46<br>260.84–335.97 | 273.15<br>240.17–333.9 | **90.93**<br>72.65–232.46 |
| Wake delay · p95 (µs ↓) | 615.65<br>568.67–660.11 | 629.44<br>599.06–645.37 | **468.11**<br>263.24–554.19 |
| Wake delay · p99 (µs ↓) | 878.79<br>786.37–1,271.74 | 823.28<br>796.97–913.63 | **626.13**<br>595.73–656.84 |
| Wake delay · maximum (µs ↓) | 1,425.28<br>857.47–2,173.17 | 1,489.66<br>876.19–3,406.14 | **765.38**<br>740.44–787.03 |
| Wake-ups over 1 ms late (per 240 ↓) | 2<br>0–5 | 1<br>0–2 | **0**<br>0–0 |

## CPU and memory

| Measurement | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: |
| getpid (ns ↓) | 288.64<br>214.72–294.19 | 208.23<br>197.32–290.79 | **114.02**<br>113.11–153.05 |
| First touch · default (ns/4 KiB ↓) | 704.74<br>658.76–732.42 | 174.4<br>114.48–282.62 | **114.29**<br>113.05–213.91 |
| First touch · NOHUGEPAGE (ns/4 KiB ↓) | **666.44**<br>657.96–694.28 | 801.4<br>780.63–847.55 | 720.81<br>714.41–779.32 |
| Pipe round trip (µs ↓) | 58.57<br>11.35–65.64 | 41.56<br>34.31–46.89 | **9.92**<br>7.66–10.64 |
| Futex round trip (µs ↓) | 42.28<br>6.76–65.85 | 46.12<br>28.38–47.23 | **12.03**<br>7.48–12.9 |
| Fork, exit and wait (µs ↓) | 1,079.4<br>259.64–1,635.23 | 1,362.89<br>1,118.89–1,891.96 | **264.5**<br>107.42–460.7 |
| Memory copy (MiB/s ↑) | 16,529.64<br>15,911.49–17,180.94 | 12,323.13<br>11,391.29–12,845.05 | **17,349.82**<br>17,211.33–17,623.66 |

## Storage

| Measurement | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: |
| Sequential read (MiB/s ↑) | 692.52<br>684.66–752.42 | 1,388.75<br>1,154.55–1,595.98 | **1,515.6**<br>1,459.1–1,794.92 |
| Sequential write (MiB/s ↑) | 1,124.18<br>1,039.04–1,196.03 | **1,640.48**<br>1,519.94–1,653.33 | 1,621.96<br>1,447.32–1,719.74 |
| 4 KiB read · 1 thread (IOPS ↑) | 13,751.8<br>13,306.2–14,137 | **14,554.7**<br>11,875.1–15,109.2 | 14,502.6<br>13,114.9–15,421.9 |
| 4 KiB read · 8 threads (IOPS ↑) | 95,923.4<br>94,328.9–99,263.2 | **101,074.1**<br>99,045.7–103,034.7 | 93,884.4<br>89,115.3–96,031.1 |
| 4 KiB sync write · 1 thread (IOPS ↑) | 1,260.7<br>1,232.5–1,332.2 | 1,234.6<br>1,233.8–1,365.8 | **1,312.8**<br>1,282.2–1,332.6 |
| 4 KiB sync write · 8 threads (IOPS ↑) | 5,819.8<br>5,594–6,235.7 | 5,810.5<br>5,519.4–6,307.8 | **6,207.8**<br>5,701.5–6,388.5 |

## WebGL

Chrome ran the [local WebGL page](../../bench/cross_os_webgl.html) on the Mali-G615 at 1920 × 1200. The light test measures animation callbacks. For the heavy test, the field named `fps` is 1,000 divided by the mean draw and readback time in milliseconds. It excludes waiting between callbacks. A faster draw does not guarantee more frames on screen.

| Measurement | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: |
| Light animation (fps ↑) | 46.77<br>45.68–53.98 | 20.38<br>20.35–20.45 | **92.64**<br>81.84–108.04 |
| Light frame interval · p99 (ms ↓) | 37.9<br>33.5–38.1 | 63.9<br>63.5–65.2 | **18.4**<br>18.2–18.6 |
| Four-pass draw + readback (draws/s ↑) | 20.56<br>19.95–23 | 23.9<br>22.82–24.29 | **32.02**<br>31.39–34.63 |
| Draw + readback · p99 (ms ↓) | 90.5<br>88.7–97.3 | 94.7<br>92.2–96.5 | **52.8**<br>45.2–55.3 |

## Temperatures

The native test records the hottest available CPU or DSU zone at its start and end. The first Hypernova run started at 64.2 °C. The other eight started between 47.0 and 51.2 °C.

| Measurement | Arch profile | Debian profile | Hypernova |
| --- | ---: | ---: | ---: |
| Start (°C) | 49.9<br>49.6–50.1 | 49<br>47–50.6 | 51.2<br>50–64.2 |
| End (°C) | 55.5<br>55.4–56.4 | 53.9<br>53.5–58.4 | 60<br>59.7–63.3 |

## Individual runs

The [method](../METHODS.md) describes the native workloads. The [build notes](BUILDS.md) cover test order, runtime differences and limits specific to this session. The separate [Android study](../README.md) used an earlier Hypernova run.

| Build | Native | WebGL | Resolved config |
| --- | ---: | ---: | ---: |
| Arch profile | [JSON](arch-native.json) | [JSON](arch-webgl.json) | [Config](arch.config) |
| Debian profile | [JSON](deb-native.json) | [JSON](deb-webgl.json) | [Config](deb.config) |
| Hypernova | [JSON](hypernova-native.json) | [JSON](hypernova-webgl.json) | [Config](../../config/tb373fu-v9.1.config) |
