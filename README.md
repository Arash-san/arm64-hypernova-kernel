# Hypernova Linux Kernel for ARM64

![Hypernova Linux kernel for ARM64. Designed for a responsive Omarchy desktop under load.](assets/hypernova.png)

**Hypernova is a Linux kernel configuration and scheduler patch for [Omarchy](https://github.com/omacom/omarchy) on ARM64.** We built it to keep the desktop responsive while other apps compete for CPU time. You can build it with the drivers your device already uses and run the same tests we used to choose the settings.

**Hypernova led on [18 of 22 reported performance metrics](results/profiles/README.md)** in a comparison of three Linux 7.2.12 builds on one ARM64 tablet. We compared three-run medians against builds using selected Arch Linux ARM and Debian 13 backports settings. Hypernova led on all five timer metrics and all four WebGL metrics in the report.

The two sequential I/O rows come from an earlier benchmark that did not verify completed byte counts. Excluding both rows, Hypernova led on **17 of 20** metrics. [Read the measurement caveats](results/profiles/BUILDS.md#data-checks).

**[Omarchy Touch](https://github.com/Arash-san/omarchy-touch)** · [Battery results](results/battery/README.md) · **[Build for your board](TUNING.md)** · [Core settings](config/hypernova-core.fragment) · [Scheduler patch](patches/0001-bore.patch) · [Test results](#benchmarks)

## Why Hypernova?

At 120 Hz the desktop has about **8.3 milliseconds** to prepare each frame. If a task wakes up 6 ms late, it has already spent most of that time waiting. A fast average can hide those occasional delays. That is why we track both a typical wake-up and the slowest few.

[Linux already supports ARM64](https://docs.kernel.org/arch/arm64/index.html). Our Omarchy port already booted, but under load some timer wake-ups arrived several milliseconds late. We wanted to reduce those long waits and find out what that would cost in other workloads.

**Do I need Omarchy?** The kernel settings are independent of the desktop. You can try them on another Linux distribution if you have a compatible kernel for your board. So far we’ve tested [one device](#benchmarks).

## Build your own kernel

Start with the Linux source and configuration that already boot your device. [Check the BORE patch, merge the core settings and review the changes](TUNING.md) before building. Keep a working recovery kernel. This repository supplies the changes to apply to your source tree. It contains no complete kernel tree or ready-to-flash image.

| What changes | Why try it? |
| --- | --- |
| **CPU scheduling** | The [BORE patch](patches/0001-bore.patch) favors short bursts of work in Linux’s fair scheduler. You can also load a separate scheduler such as bpfland through [sched_ext](https://docs.kernel.org/scheduler/sched-ext.html) to compare how it shares CPU time. |
| **Memory allocation** | [Transparent huge pages](https://docs.kernel.org/admin-guide/mm/transhuge.html) let Linux back several small writes with one large allocation. The tests include a second pass that asks Linux to avoid huge pages. |
| **Compilation** | Clang’s full link-time optimization lets the compiler optimize across kernel source files. Allow more time and memory for the build. |

[Compare the settings with Arch Linux ARM and Debian](config/COMPARISON.md) · [See what the core settings leave to your board](config/README.md)

## How the builds evolved

The numbers identify **experiments in the Omarchy port**. We called the original build v0. The name Hypernova first appeared at v9. Its follow-up, **v9.1**, is the build in the comparison below. Both v0 and v9.1 use **Linux 7.2.12**. The [build history](results/HISTORY.md) preserves measurements from the earlier experiments. This repository has no downloadable images for those builds.

| Experiment | What we learned or changed |
| --- | --- |
| **v0 → v1a / v1b** | Measured the original port, then tried faster CPU frequency changes and a scheduler that accounts for short bursts of work. |
| **v2 → v3** | Tried full link-time optimization. With a different scheduler in v3, starting a process took longer and the longest timer delays grew. We dropped that variant. |
| **v4 → v5** | Compared three kernel timer frequencies, then added the ability to switch schedulers without rebuilding. |
| **v6 → v8** | Tuned CPU speed and idle states, tried adaptive display refresh and tested larger memory pages. |
| **v9 → v9.1** | An experimental storage mode caused two lockups. We reverted it and restored the tracing support that bpfland needed to start. |

## Benchmarks

### Tested on the Lenovo Idea Tab Pro

We ran two studies on one **Lenovo Idea Tab Pro (TB373FU)**. Each setup ran the same [original native benchmark](results/profiles/BUILDS.md#data-checks) three times. Each study has its own Hypernova measurements.

### Where Hypernova led and where it fell behind

We booted three kernels built from the same Linux 7.2.12 source with the same Lenovo drivers and Omarchy desktop. The Arch Linux ARM and Debian backports configurations we examined omit the storage driver this tablet needs. We kept the working drivers and applied [selected settings from each distribution](results/profiles/BUILDS.md) to create the **Arch profile** and **Debian profile**.

[![Hypernova led 5 of 5 timer metrics, 6 of 7 CPU and memory metrics, 3 of 6 storage metrics and 4 of 4 WebGL metrics on the Idea Tab Pro.](assets/kernel-profiles.png)](assets/kernel-profiles.png)

- **Timer delays under load.** Hypernova’s 99th-percentile delay was **0.626 ms**, 29% lower than the Arch profile and 24% lower than the Debian profile. Of 720 wake-ups, 7 arrived more than 1 ms late on Arch, 3 on Debian and **0 on Hypernova**.
- **Graphics.** Hypernova completed **32.02 WebGL draws per second** in the heavy test, 56% more than the Arch profile and 34% more than the Debian profile. This measures drawing and reading a pixel back. Display refresh still limits what reaches the screen.
- **Storage and memory.** The Debian profile led sequential writes and both random read tests. It handled **8% more eight-thread random reads** per second than Hypernova. The Arch profile was fastest on the first write to fresh memory when the program requested no huge pages.

**How consistent were the results?** On **11 metrics**, all three Hypernova runs beat every run from both other builds. For the other seven metrics where Hypernova led, the ranges overlapped. Five metrics describe one timer workload and four come from two WebGL phases. The tally gives a small lead the same weight as a large one.

We ran each build three times on a single boot. Temperature, charge state and display refresh varied. Hypernova also used different compiler and scheduler settings and disabled two hardening options that both other builds enabled.

[See all 22 medians and ranges](results/profiles/README.md) · [Compare build settings](results/profiles/BUILDS.md) · [Explore offline](results/profiles/compare.html)

### How did the original port and stock Android compare?

This earlier study compared the complete software stacks. Drivers, temperature, filesystems and power conditions differed.

| Chart label | What ran on the tablet |
| --- | --- |
| Linux v0 | Original Omarchy port, Linux 7.2.12 build #10 |
| Android 16 | Stock Lenovo software, Linux 6.1.138 |
| Hypernova | Omarchy with Hypernova v9.1, Linux 7.2.12 build #7 |

The build numbers after `#` come from local kernel builds. They do not indicate which experiment came first. The [full tablet configuration](config/tb373fu-v9.1.config) comes from the running #7 kernel. It references an external initramfs and disables some hardening features. Use the [core settings](config/hypernova-core.fragment) for a new port.

### Fewer long delays, slower typical wake-ups

**None of Hypernova’s 720 wake-ups were more than 1 ms late.** The original Omarchy build had 45 such delays and Android had 11. The original build had the shortest typical wait.

![Median wake-up delays were 0.074 ms on Linux v0, 0.137 ms on Android and 0.251 ms on Hypernova. The 99th percentiles were 6.831, 1.744 and 0.673 ms respectively.](assets/wake-ups.png)

Four threads kept the CPU busy while a timer woke 120 times a second. The middle delay is **p50**. About 99% of wake-ups in a run were at or below **p99**. The chart takes the median of each statistic across three runs. This test measures timer delays. It cannot tell us how many frames reached the screen or how quickly a tap appeared.

[All runs and ranges](results/README.md) · [Methods and limitations](results/METHODS.md) · [Explore the data offline](results/cross-os-benchmark-v0-v9-android.html)

### How much did memory policy matter?

The test writes one byte every 4 KiB across a fresh 64 MiB region. A larger page can cover several writes. The number below is time per write, including the work of allocating memory as needed.

![With default settings, Hypernova took 116.4 ns per write. Asking Linux to avoid huge pages raised that to 732.2 ns.](assets/first-touch.png)

Hypernova took **116 ns** per write with its default settings and **732 ns** when the program requested no huge pages. That narrowed the gap with Android considerably. The program did not verify the actual page sizes allocated.

### Which storage workload matters?

![Hypernova led single-thread 4 KiB random reads at 14,961 operations per second. Android led synchronous writes at 20,373.](assets/storage.png)

Hypernova read more 4 KiB blocks per second. Android finished far more single-threaded writes that waited for storage to confirm completion. The two Omarchy builds used Btrfs and Android used F2FS.

### How did the graphics tests compare?

In Chrome, Hypernova ran the light animation at **119 fps** and Android at **60 fps**. The heavy shader reversed the order, with **43 draws per second on Android** and **34 on Hypernova**. Refresh policy and drivers affect both results. The original port timed out. [See all three WebGL runs](results/README.md#chrome).

### What could we measure in standby?

Hypernova used **80 mAh in 2 h 40 min 47 s** of suspend, averaging **29.9 mA** in one observation. On stock Android, the tablet spent **97.7% of screen-off time suspended** in the longer unplugged run. Its charge counter stayed at 14%. One observed Android step was 102 mAh, larger than the whole change measured on Hypernova. These readings cannot establish which system lasts longer.

[Android charging and standby chart](results/battery/README.md) · [Hypernova sleep log](results/sleep-meter.log) · [Test conditions](results/METHODS.md#standby-measurement)

### Did every build get faster?

![Memory copy throughput climbed from 9,245 MiB/s on v2 to 16,964 on v6 and stayed near 17,000 through v9.1.](assets/builds.png)

The biggest gain in memory copying came between v5 and v6. Later builds stayed close to that level. These are single development runs from a different test suite. [Compare the three v4 builds](results/HISTORY.md#three-ways-to-schedule-work) or [see the scheduler and GPU trials](results/HISTORY.md#scheduler-trials).

The companion project [Omarchy Touch](https://github.com/Arash-san/omarchy-touch) contains the desktop, keyboard and pen components. Board drivers, boot images and firmware are outside this release.

## Development and next tests

**Gemini 4 Neon** contributed to kernel optimization, scheduler experiments and benchmarking. **Fable 5.2** contributed to kernel and device integration, including the bootloader memory map. [Upstream projects and full credits](CREDITS.md)

We plan to keep tuning Hypernova and record the results of each revision in the [build history](results/HISTORY.md). Our next priorities are to improve random reads while preserving short wake-up delays, compare schedulers with the same hardening settings, and repeat the tests across multiple boots in different orders. Battery life and performance on a second ARM64 board are still open questions. [Contribute a measurement](CONTRIBUTING.md).

## Run the suite

Use a Linux ARM64 machine with a C compiler, Make and static libc development files. The default build targets ARMv8.5-A with LSE. See [target selection](TUNING.md) for older CPUs and cross-compilation.

```sh
make -C bench
make -C bench test
scratch=$(mktemp -d /var/tmp/hypernova.XXXXXX)
./bench/cross_os_bench --label linux --dir "$scratch" --runs 3 --out linux.json
```

New runs record sequential byte counts and sync success. If a storage test fails, the program exits without producing a new JSON report. Use a fresh output path for each attempt.

Choose a filesystem with at least 512 MiB of free space plus headroom. Each run writes a temporary file, performs random I/O, and loads the CPU. Check the `odirect` field and inspect the destination mount before comparing storage results.

<details>
<summary><strong>Compare with Android using the same binary</strong></summary>

Use an authorized ADB connection to a compatible ARM64 device. Run these commands from the checkout containing the binary used above.

```sh
adb push bench/cross_os_bench /data/local/tmp/cross_os_bench
adb shell chmod 755 /data/local/tmp/cross_os_bench
adb shell /data/local/tmp/cross_os_bench --label android --dir /data/local/tmp --runs 3 --out /data/local/tmp/android.json
adb pull /data/local/tmp/android.json .
```

Record the device build, filesystem, charge state and temperature alongside the JSON. Keep the same workload order and allow the device to cool between configurations.

</details>

<details>
<summary><strong>Run WebGL 2 and Speedometer 3.1</strong></summary>

The [Node runner](bench/run_chrome_cross_bench.mjs) uses built-in WebSocket and fetch. The reference setup used Node 26 and Chrome. On Wayland it launches `google-chrome-stable` with a temporary profile.

```sh
node bench/run_chrome_cross_bench.mjs --label linux --runs 3 --out chrome-linux.json
```

On Android, open Chrome to a disposable blank tab. The runner navigates the first available page. With an authorized device connected, forward the debugger and reverse the local workload port.

```sh
adb forward tcp:9222 localabstract:chrome_devtools_remote
adb reverse tcp:18765 tcp:18765
node bench/run_chrome_cross_bench.mjs --attach --label android --runs 3 --out chrome-android.json
adb reverse --remove tcp:18765
adb forward --remove tcp:9222
```

The [WebGL page](bench/cross_os_webgl.html) runs locally. Speedometer requires access to browserbench.org. Save the console log as well. The runner writes the final JSON after both phases finish.

</details>

Independent community project. [License](LICENSE) · [Attribution and third-party terms](CREDITS.md)
