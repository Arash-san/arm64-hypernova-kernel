# How to read the measurements

[Results](README.md) · [Earlier kernel experiments](HISTORY.md)

This page describes the original Omarchy, Hypernova and Android study. The [three Omarchy builds](profiles/README.md) used the same native binary and WebGL page in a separate session. See [its test conditions](profiles/BUILDS.md) for differences.

## Scope

One Lenovo TB373FU ran two Linux setups and stock Android 16. The same static ARM64 C program ran three times per setup. This compares complete configurations. It cannot assign a change to the compiler, scheduler or kernel alone. Android started the native test charging at 24%. The Linux exports have blank battery fields. Starting temperatures, software stacks and filesystems differed.

The published Android metadata omits display identifiers. All run values are unchanged. The report reads individual `runs` entries and recalculates medians and ranges. The JSON summary retains some values at higher precision than the individual IOPS entries. A run's p99 is a percentile within that run. The displayed median of three p99 values is distinct from a pooled percentile. The range describes the three observations, not a confidence interval.

## Native workloads

- **CPU and IPC.** The program times 500,000 direct getpid syscalls, 20,000 pipe and futex round trips each, and 400 fork, exit and wait cycles.
- **First touch.** Eight fresh 64 MiB mappings per policy. Time only the loop that writes one byte per 4 KiB stride. The second pass requests `MADV_NOHUGEPAGE` where defined. The program does not verify acceptance or count actual page sizes. The two passes always run in the same order.
- **Memory copy.** Thirty-two 64 MiB copies after warmup. The code divides bytes by 1,048,576 and elapsed seconds, so the printed unit is MiB/s even where field names end in `_mbs`.
- **Timer.** Four CPU workers, 240 absolute monotonic deadlines per run, spaced 8,333,333 ns apart. Each observation measures time after its deadline. The JSON field `timer_120hz_drops_1ms` counts delays strictly above 1 ms. There is no display in this test. The headline sums three runs per system.
- **Storage.** A 512 MiB temporary file, sequential 1 MiB transfers and 4 KiB random operations on one and eight threads. The sequential write includes fdatasync. Random writes request O_DSYNC. All nine initial opens reported O_DIRECT. Filesystem behavior, accepted flags, caching and completion of every transfer were not independently verified. Report these as filesystem results. The [historical sequential I/O code](profiles/BUILDS.md#reproducing-the-historical-executable) assumed full transfers and ignored sync failures. Its sequential rates remain unverified.
- **Temperature.** The program samples the highest readable CPU or DSU zone on entry and exit. Android's −1 sentinel means unavailable. No continuous temperature trace exists.

## Browser and sleep

The WebGL page runs a light animation-frame loop and a four-pass shader with a pixel readback at 1920 × 1200. Browser pacing can reflect refresh policy and driver behavior. The [Android log excerpt](android-webgl.log) is the source for Android FPS. The later Speedometer step could not load, leaving no complete Android browser JSON. The [Linux export](chrome-bench-omarchy-v9.1.json) includes both phases and Speedometer 3.1. The v0 browser suite timed out.

### Standby measurement

The [Hypernova sleep log](sleep-meter.log) records 80 mAh over 9,647 seconds. Dividing the charge used by elapsed hours gives **29.9 mA**. The gauge reported discharging at both endpoints. This single interval measures the whole tablet in suspend. It does not establish a runtime estimate or the effect of a kernel change.

We excluded the [first stock Android attempt](android-standby-excluded.json). The first sample was taken before USB disconnection and the second after reconnection. The reported charge rose from 2,448 to 2,652 mAh over 688.2 seconds, from 24% to 26%. We cannot separate charging from standby consumption in that interval. There is no matching v0 sample.

In [two later Android sessions](battery/README.md) we recorded current at the battery for one minute while connected to the laptop. We then unplugged USB, verified discharging on the tablet and captured both endpoints locally. The logger used no wake lock. We checked Android BatteryStats for time on battery, screen-off time and screen-off uptime. The extra [current samples](battery/hour-trace.csv) in the longer run were only available while the CPU was awake.

The unplugged counter stayed at 1,326 mAh in the pilot and 1,428 mAh in the longer session. Both values reflect the same 102 mAh per displayed percentage point as the USB readings. We report each duration and the estimated fraction suspended, with no conversion from a flat counter to milliamps.

A battery-life comparison would need matched starting charge, temperature, radios, accessories, duration and background activity. Use a finer gauge or repeat long runs that span several charge steps.

## Rebuild the publication

Use Python 3.10 or later, librsvg's `rsvg-convert`, Adwaita Sans and Adwaita Mono. Run from the repository root.

```sh
python3 scripts/cover.py
python3 scripts/figures.py
python3 scripts/report.py
python3 scripts/profiles.py
python3 scripts/battery.py
```

The [figure generator](../scripts/figures.py) produces GitHub-ready PNGs. The [report generator](../scripts/report.py) creates the Markdown tables and offline explorers. The [profile generator](../scripts/profiles.py) rebuilds the separate Linux comparison, including its chart. Open [the Android comparison](cross-os-benchmark-v0-v9-android.html), [build history](kernel-evolution-v0-to-v9.html) or [Linux profiles](profiles/compare.html) from a local checkout in a browser to switch metrics. No server or external scripts are required.

The historical archives contain selected fields with their source filenames. The development harness used different workloads, including a separate GPU benchmark. Keep those values within their original series. [The three v4 entries](v4.json) each match a CPU and GPU export by build label and kernel identification. The 300 Hz row also appears in the [later series](history.json). It counts as one observation.

For repeatable tests against other kernels, use the [configuration comparison and matched runs](../config/COMPARISON.md). Its distribution columns describe build settings only.

The [native source](../bench/cross_os_bench.c), [WebGL workload](../bench/cross_os_webgl.html) and [Chrome runner](../bench/run_chrome_cross_bench.mjs) are included in this checkout.
