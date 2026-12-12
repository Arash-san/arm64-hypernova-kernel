# How Hypernova compares with other ARM64 kernel configurations

[Project overview](../README.md) · [Measured results](../results/README.md) · [Build guide](../TUNING.md)

**Which settings differ?** The Hypernova reference build combines a 300 Hz kernel tick, a choice of schedulers and full link-time optimization. Arch Linux ARM also selects dynamic preemption. Debian also enables transparent huge pages by default. Both distribution configs retain two hardening options disabled in the reference build.

**Which ran faster on the tablet?** Hypernova led on [18 of 22 three-run medians](../results/profiles/README.md#best-medians-by-category). The Debian profile led three storage metrics and the Arch profile led one memory metric. That test used the Lenovo tree with selected Arch Linux ARM and **Debian backports** settings from Linux 7.2.12. The table below documents the distribution files, including Debian **stable** 6.12.117. [See the exact tested configurations](../results/profiles/BUILDS.md).

## Three configurations

| Setting | Arch Linux ARM | Debian 13 arm64 | Hypernova on Omarchy |
| --- | --- | --- | --- |
| Source | [7.2.12-1 build input](https://github.com/archlinuxarm/PKGBUILDs/blob/0e55b970ab6f10c2c1b1bbe8e31bbd3d9ca0e74b/core/linux-aarch64/config) | [6.12.117-1 headers](https://snapshot.debian.org/mr/file/14f57f88ec6e21f3eb6952d9999250c751e769d9/info) | [7.2.12 #7 running config](tb373fu-v9.1.config) |
| Kernel tick rate | 1,000 Hz | 250 Hz | 300 Hz |
| Preemption | Full, dynamic | Voluntary | Full, dynamic |
| BORE patch selected | Absent | Absent | Yes |
| sched_ext support | Absent | Off | On |
| Base page size | 4 KiB | 4 KiB | 4 KiB |
| Transparent huge pages | Off | Always | Always |
| Link-time optimization | Off | Off | Full, Clang |
| Strong stack protector | On | On | Off |
| ARM64 branch target identification | On | On | Off |
| Hardened usercopy | Off | On | Off |
| MediaTek UFS storage driver | Off | Off | Built in |

“Absent” means the symbol was missing from that file. “Off” means the config explicitly deselected it or selected the alternative. A build option such as sched_ext only enables the feature. A scheduler still has to be loaded. The [core fragment](hypernova-core.fragment) leaves the security and device-specific options to your board.

The Arch file is the input to the [7.2.12-1 package recipe](https://github.com/archlinuxarm/PKGBUILDs/blob/0e55b970ab6f10c2c1b1bbe8e31bbd3d9ca0e74b/core/linux-aarch64/PKGBUILD). Its header says 7.2.10, the version that last generated the input. The Debian file is the resolved configuration shipped with the standard arm64 headers. No installed Arch or Debian kernel was sampled on the test tablet.

<details>
<summary>Reproduce the table or check your own kernel</summary>

From the repository root, use Bash, curl, GNU ar and tar with xz support, sha256sum and Python 3. The commands download two pinned files into a fresh directory, verify them and extract only the Debian configuration.

```bash
(
  set -euo pipefail
  work=$(mktemp -d)
  root=$PWD
  cd "$work"
  rev=0e55b970ab6f10c2c1b1bbe8e31bbd3d9ca0e74b
  curl -fsSL "https://raw.githubusercontent.com/archlinuxarm/PKGBUILDs/$rev/core/linux-aarch64/config" -o arch.config
  curl -fsSL https://snapshot.debian.org/file/14f57f88ec6e21f3eb6952d9999250c751e769d9 -o headers.deb
  sha256sum -c <<'SUMS'
ba79ced759e4f4809f99a262ee839c382b66d98ae6b0c424c9ced4675b2157f0  arch.config
6e6637e1a67f50ff832900053ab25111bc971e18d630c9f60924d9dcbd59153f  headers.deb
SUMS
  ar p headers.deb data.tar.xz | tar -xOJf - ./usr/src/linux-headers-6.12.117+deb13-arm64/.config > deb.config
  echo '9fc6e24893cbeb3af83d245f267dc89cc61467078d55eb58b2346a93f86406a4  deb.config' | sha256sum -c -
  python3 "$root/scripts/compare_configs.py" arch.config deb.config "$root/config/tb373fu-v9.1.config"
  printf 'Files saved in %s\n' "$work"
)
```

For your own build, run `python3 scripts/compare_configs.py /path/to/your/.config config/tb373fu-v9.1.config`. The [script](../scripts/compare_configs.py) prints a Markdown table. A dash marks a missing symbol. Supply full uncompressed configs.

</details>

## Performance tests

The Lenovo Idea Tab Pro boots from storage served by the MediaTek UFS driver. Both distribution files disable `CONFIG_SCSI_UFS_MEDIATEK`. Using either unchanged would leave out that storage driver. Choose the comparison that answers your question.

| Question | Keep fixed | Change |
| --- | --- | --- |
| Does the Hypernova profile help this port? | One working board tree, drivers, hardening, toolchain and Omarchy installation | The board baseline versus the [core settings and patch](../TUNING.md) |
| Which change helps? | Same baseline, workload and runtime settings | One variable per pair, such as 300 versus 1,000 Hz with full preemption, or huge pages on versus off |
| Does Hypernova outperform a distribution kernel? | One ARM64 board supported by both kernels, the same filesystem and desktop | A named distribution kernel with matching modules versus a Hypernova build for that board |

If a distribution config needs board patches, label the result as an adapted build. The [v4 trials](../results/HISTORY.md#three-ways-to-schedule-work) tested three tick and preemption combinations in a custom kernel. None of those rows represents a distribution kernel.

### Collect a matched pair

1. Record the exact source revisions, resolved configs, module sets, boot arguments and active scheduler. Confirm the display, storage, input, suspend and recovery path work on both builds.
2. Use the [same benchmark binary](../README.md#run-the-suite) on both. Save its SHA-256. Keep power source, governor, charge range, brightness, display rate, filesystem, free space and background services the same. Allow the tablet to return to a similar starting temperature.
3. Run both orders, A then B and B then A, with three repetitions per visit. Keep each visit’s JSON separate. Record failures and throttling. Report the run range alongside each median.
4. Compare typical and p99 timer delays, the count over 1 ms, throughput and synchronous writes. For graphics, hold browser, GPU driver and resolution fixed and record frame times. For battery life, measure separate unplugged, equal-duration idle and active sessions with the same workload and charge meter.
5. [Submit the raw runs and conditions](../CONTRIBUTING.md). Keep results for each board separate. A timer test alone cannot establish smooth scrolling, touch latency or battery life.
