# Contributions and upstream projects

Hypernova grew out of an independent [Omarchy](https://github.com/omacom/omarchy) port. The tested builds use the device support from [blackmallangcow/buntos-TB375FC](https://github.com/blackmallangcow/buntos-TB375FC).

## Kernel and scheduler work

- The [BORE patch](patches/0001-bore.patch) credits Piotr Gorski. See [firelzrd/BORE](https://github.com/firelzrd/bore-scheduler) and [CachyOS](https://github.com/CachyOS/linux-cachyos).
- [sched-ext/scx](https://github.com/sched-ext/scx) provides the userspace schedulers used in the trials. Their binaries are separate from this repository.
- Linux, LLVM, Mesa, Chrome and [Speedometer](https://browserbench.org/Speedometer3.1/) form part of the build and measurement environment.

## Development record

| Model | Work assisted |
| --- | --- |
| Gemini 4 Neon | ARM64 kernel optimization, compiler experiments, scheduler trials, C benchmark and Chrome workloads |
| Fable 5.2 | Kernel and device integration, including work on the bootloader memory map |
| Claude Opus 5.5 | Kernel and device integration and review of the Android comparison |
| GPT-6.3 Astra | Recalculation from individual runs, configuration comparisons, publication graphics, offline reports, storage error checks and documentation |

## Distribution terms

The [MIT license](LICENSE) covers Arash Ahmadi’s original configuration fragments, tuning scripts, benchmark tools, documentation, reports and artwork. The [BORE patch](patches/0001-bore.patch) and Linux-derived kernel material retain [GPL-2.0-only](LICENSES/GPL-2.0-only.txt) terms and upstream notices. The full configurations record experimental builds. No distribution kernel binaries, firmware or proprietary drivers are bundled.
