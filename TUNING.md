# Build a Hypernova kernel for your ARM64 board

[Kernel files](config/README.md) · [Project overview](README.md) · [Benchmark build](#build-the-benchmark-for-the-target)

Use a **clean, disposable** checkout of the Linux tree that boots your board, a working board config and an LLVM toolchain with ARM64 support. Install the build dependencies for that tree, including pahole for BTF. The reference Lenovo build used Linux 7.2.12 and Clang 19.1.7. Other trees may need changes to the patch and config.

## 1. Check the scheduler patch

From the Hypernova checkout, set the two paths below to the working board tree and its saved configuration. The commands use a separate output directory. The patch modifies the disposable source checkout.

```sh
profile="$PWD"
tree=/absolute/path/to/board-linux
base=/absolute/path/to/working-board.config
out=$(mktemp -d)
git -C "$tree" apply --check "$profile/patches/0001-bore.patch"
```

If the check fails, stop and inspect the differences. A tree with BORE already integrated needs no second patch. For a compatible tree without BORE, apply it once.

```sh
git -C "$tree" apply "$profile/patches/0001-bore.patch"
```

## 2. Merge and inspect the configuration

```sh
cd "$tree"
scripts/kconfig/merge_config.sh -m -O "$out" "$base" "$profile/config/hypernova-core.fragment"
make O="$out" ARCH=arm64 LLVM=1 olddefconfig
scripts/diffconfig "$base" "$out/.config"
grep -E '^CONFIG_(LTO_CLANG_FULL|SCHED_BORE|SCHED_CLASS_EXT|DEBUG_INFO_BTF|TRANSPARENT_HUGEPAGE)=' "$out/.config"
```

Review dependencies for any missing selections and confirm the board drivers are still present. Keep your existing hardening settings. The core fragment deliberately omits the reference build's tree-specific O3 switch, device paths, base page size and hardening reductions. The [historical profile](config/arm64-hypernova.fragment) records additional experiments.

## 3. Compile in the output directory

```sh
make O="$out" ARCH=arm64 LLVM=1 -j2 Image modules dtbs
printf 'Build outputs in %s\n' "$out"
```

The kernel image is under `arch/arm64/boot/Image` in the output directory. Build parallelism is conservative because full LTO uses significant memory. The image, modules and device trees still require your board's packaging process. Keep a working boot path and matched module set.

The Lenovo reference depends on an earlier patched source tree and external initramfs. These generic commands do not reproduce a flashable Lenovo image.

## Test one change at a time

| Change | What to record |
| --- | --- |
| Transparent huge pages | Supported sizes, enabled policies and page allocation counters. Compare both first-touch passes. |
| CPU frequency and scheduling | Active scheduler and governor, cluster limits, timer p50 and p99, temperature at both ends. |
| Block queues | Filesystem, mount options, direct I/O flag and one-thread versus eight-thread results. |
| GPU and audio | Driver, display mode, browser version and any changes to realtime limits. |

The [runtime example](tuning/apply-arm64-tuning.sh) touches all matching nonrotating SCSI and NVMe queues, sets CPU rate limits and requests GPU changes. It reports accepted, skipped and failed writes and has no automatic restoration. It exits nonzero if a write fails or none succeed. Record original values first, try a single setting in isolation, then read it back. Retest after restoring the baseline.

[Chrome flags](tuning/chrome-gpu-flags.conf), [Mesa settings](tuning/90-panthor-mesa.conf) and [PipeWire limits](tuning/95-pipewire-rt.conf) are separate examples. Apply only the pieces relevant to your test.

## Build the benchmark for the target

The [Makefile](bench/Makefile) defaults to `-march=armv8.5-a+lse`. For a broader AArch64 baseline, build in a fresh checkout with the following flags. Supply `CC=aarch64-linux-gnu-gcc` when cross-compiling on a machine with that cross toolchain and static libc.

```sh
make -B -C bench CFLAGS="-static -O2 -march=armv8-a -pthread -Wall -Wextra"
file bench/cross_os_bench
sha256sum bench/cross_os_bench
```

Check that the output is a static AArch64 ELF and use that same file on both systems. The first-touch workload always steps by 4 KiB. Record `getconf PAGESIZE` and distinguish systems with larger base pages.
