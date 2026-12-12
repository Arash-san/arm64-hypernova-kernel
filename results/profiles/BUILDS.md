# What ran on the tablet

[Results and ranges](README.md) · [Runtime snapshots](conditions.json) · [Unmodified distribution settings](../../config/COMPARISON.md)

The test asked how three sets of kernel settings would behave on one Omarchy installation. Each build booted natively on the Lenovo Idea Tab Pro (TB373FU). All used the same patched Linux 7.2.12 source tree, Lenovo device tree, 4 KiB base pages, Clang 19.1.7, Btrfs, schedutil CPU frequency control and Omarchy display governor. Each had its own matching modules.

## Build inputs

The stock distribution configs omit the MediaTek UFS driver that serves the tablet’s internal storage. For the two experimental builds we started with the known working tablet config and applied a subset of each distribution’s scheduling, compilation, memory and hardening settings. Other board settings and driver changes carried over. Neither experimental build represents the complete distribution kernel.

| Setting | Arch profile | Debian profile | Hypernova v9.1 |
| --- | --- | --- | --- |
| Resolved configuration | [arch.config](arch.config) | [deb.config](deb.config) | [Reference config](../../config/tb373fu-v9.1.config) |
| Kernel tick | 1,000 Hz | 250 Hz | 300 Hz |
| Preemption | Full, dynamic | Lazy | Full, dynamic |
| BORE compiled in | No | No | Yes |
| sched_ext at measurement | Unavailable | Disabled | bpfland 1.1.5 |
| Transparent huge pages | Off | Always | Always |
| Compiler | Performance, no LTO | Performance, no LTO | -O3, full LTO |
| Strong stack protector and ARM64 BTI | On | On | Off |
| Hardened usercopy | Off | On | Off |

The [Arch fragment](arch.fragment) takes its settings from the [Arch Linux ARM 7.2.12-1 package input](https://github.com/archlinuxarm/PKGBUILDs/blob/0e55b970ab6f10c2c1b1bbe8e31bbd3d9ca0e74b/core/linux-aarch64/config). The [Debian fragment](deb.fragment) uses [Debian 13 backports 7.2.12-1~bpo13+1](https://snapshot.debian.org/mr/binary/linux-headers-7.2.12+deb13-arm64/7.2.12-1~bpo13+1/binfiles). The 6.12 stable config in the separate settings comparison selects voluntary preemption, which this ARM64 7.2.12 tree does not offer. Using backports kept the Linux version aligned.

The fragment headers identify the input hashes. Each file lists the switches requested, with unselected or missing options marked off. The resolved configs record what Kconfig accepted and the [snapshots](conditions.json) include the matching SHA-256 from each running kernel. The full configs reference external build inputs. They are provided for inspection.

From the repository root, compare the settings that survived the build.

```sh
python3 scripts/compare_configs.py results/profiles/arch.config results/profiles/deb.config config/tb373fu-v9.1.config
```

## Measurement conditions

- **Order.** Arch profile, Hypernova, Debian profile. One boot per measured build. The USB network timed out while collecting the Arch log after both benchmarks had finished. The original files remained on the tablet and matched the laptop copies. The Debian trial used Wi-Fi for control.
- **Native test.** The [same static binary](#data-checks) ran three times per boot starting about 50 seconds after startup. The temporary directory was on Btrfs. All nine runs reported direct I/O. See [workload definitions](../METHODS.md) for timing and storage limitations.
- **Graphics.** Chrome 158.0.8127.107, Panfrost on Mali-G615, 1920 × 1200 WebGL canvas. The [same page](../../bench/cross_os_webgl.html) ran three six-second light and heavy pairs after the native suite. This session ended after WebGL and skipped Speedometer.
- **Power and refresh.** USB power was connected throughout. Battery status was charging before each native test and discharging at the last Hypernova snapshot. The adaptive display setting varied from 30 to 120 Hz. The snapshots give readings at the boundaries, without a continuous trace. Battery endurance was not measured.

Several variables changed together, including the compiler options and hardening. The boot order was fixed and the starting temperatures differed. Treat the results as observations of these setups. They cannot establish which switch caused a gain or how other devices would perform.

## Data checks

The benchmark JSON preserves all measured run values. The exports omit browser identity and screen metadata, shorten randomized scratch paths to `/var/tmp` and keep the battery readings in the snapshots because the native battery fields were blank. The chart and summary read the individual runs. Regenerate them with `python3 scripts/profiles.py`.

| Test input | SHA-256 |
| --- | --- |
| Native benchmark binary | `7e02102029f5a1fb45787a1f8e90cf1747e0064fccdeed3e238be113a421ffca` |
| WebGL page | `4fc60add3f2eed7bec88622e8213f9e01219356c1c831f08e98eb54864f51168` |

### Reproducing the historical executable

The recorded binary used GCC 16.1.1 on ARM64 and the reference tablet’s static libc. Run these commands at the root of a full Git checkout. The native hash above identifies the executable built from [this original source](https://github.com/Arash-san/arm64-hypernova-kernel/blob/1425145003bd92ee7dff3e38743fa04c52a66aa4/bench/cross_os_bench.c).

```sh
work=$(mktemp -d)
git show 1425145003bd92ee7dff3e38743fa04c52a66aa4:bench/cross_os_bench.c > "$work/cross_os_bench.c"
cd "$work"
gcc -static -O2 -march=armv8.5-a+lse -mtune=cortex-a715 -pthread cross_os_bench.c -o cross_os_bench -lm
sha256sum cross_os_bench
```

The old code assumed a complete 512 MiB transfer even after a short read or write and ignored the sync return value. The saved runs contain no evidence of a failed transfer, but their byte counts cannot be checked. Treat both sequential rows as historical. Hypernova led sequential reads and the Debian profile led sequential writes. Removing both leaves Hypernova ahead on 17 of 20 reported metrics.

Use the [current suite](../../bench/cross_os_bench.c) for new measurements. The default build omits the Cortex-A715 tuning flag and rejects incomplete I/O, so its binary hash will differ. Run `make -C bench test` at the repository root to exercise failed and short writes, a sync error, EOF and a short read.
