# Choose a kernel configuration

Start with a configuration that boots your board. The Hypernova numbers refer to [experiments in the Omarchy port](../README.md#how-the-builds-evolved). The reference experiment, v9.1, used Linux 7.2.12.

| File | Use |
| --- | --- |
| [hypernova-core.fragment](hypernova-core.fragment) | Start here when porting. Selects compiler, preemption, scheduler and memory options present in the reference kernel. Leaves board drivers and hardening choices to the base config. |
| [tb373fu-v9.1.config](tb373fu-v9.1.config) | Full configuration extracted from the running Lenovo kernel. Use for comparison with the original patched tree. |
| [arm64-hypernova.fragment](arm64-hypernova.fragment) | Earlier experimental profile. Includes additional compression, networking and hardening changes. It differs from the final kernel. |

## Reference build

The full configuration came from `/proc/config.gz` on the Lenovo TB373FU. The running kernel matched the release, build number and timestamp in the [native measurements](../results/cross-os-omarchy-v9.1-hypernova.json).

- Linux `7.2.12-tb375fc`, build `#7 SMP PREEMPT_DYNAMIC Fri Dec 11 04:24:01 UTC 2026`
- Clang 19.1.7 and LLD 19.1.7
- Uncompressed SHA-256 `0155ce2bee64906d24a7d84c19b554bf625c123ee8cd674afa3cecb7d1277671`

The reference config names an external initramfs in the original build environment. It expects the board's patched tree and includes hardware-specific drivers. It also disables hardened usercopy, strong stack protection and ARM64 BTI. Review these choices before using any part of the full config.

## Build choices and runtime choices

| Feature | Built into the reference kernel | Observed when the config was exported |
| --- | --- | --- |
| Scheduler | BORE and sched_ext enabled | bpfland 1.1.5 active |
| Memory | 4 KiB base pages, transparent huge pages enabled | 64 KiB and 2 MiB policies set to always |
| zram | LZ4 default, LZO backend present | lzo-rle selected |

This runtime snapshot documents the boot used to export the config. It does not reconstruct the runtime state of each historical run. The experimental fragment also requests `CONFIG_ARM64_USE_LSE_ATOMICS`, which does not appear in the exported config.

[Compare Arch Linux ARM, Debian and Hypernova](COMPARISON.md) · [Build a kernel for your board](../TUNING.md) · [Project overview](../README.md)
