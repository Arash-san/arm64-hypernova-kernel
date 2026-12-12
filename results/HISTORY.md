# Kernel experiments

[Project overview](../README.md) · [Cross-system comparison](README.md) · [Offline build explorer](kernel-evolution-v0-to-v9.html)

These are individual evaluations on one Lenovo Idea Tab Pro running Omarchy. Kernel settings, userspace and test code changed along the way. Read each series independently. The three-run comparison uses a separate benchmark.

## Build labels

The project used short names for experiments. The source filenames survive in the JSON so you can follow how those names changed. The archive holds selected results, without a boot image for each trial.

| Stage | Where to find it | Question or decision |
| --- | --- | --- |
| v0 | `baseline-10` | How did the original Omarchy port perform? The 10 identifies Linux build #10. |
| v1a and v1b | `step1-turbo` and `step2-bore-lto` | Tried quicker CPU frequency changes, then the BORE scheduler patch with Clang ThinLTO. |
| v2 | `v2-fulllto-battery` and `v2-settled` | Switched to full link-time optimization and adjusted how the CPU enters idle states. A later evaluation of v2 starts the second series. |
| v3 | `v3-prjc-bmq` | The PRJC-BMQ scheduler trial had slower process creation and higher timer p99 than both v2 runs. We dropped that variant. |
| v4 | [Three timer and preemption builds](#three-ways-to-schedule-work) | Compared kernel tick rates and when another task can interrupt kernel work. |
| v5 | `v5 bpfland` | Enabled sched_ext to try alternate scheduling policies at runtime. |
| v6 and v7 | `v6 gov2` and `v7` | Tested CPU speed controls and deeper idle states. |
| v8 | `v8` and `v8 THP` | Integrated display refresh changes and tested 2 MiB transparent huge pages. |
| v9 | `v9 BORE` | Tried eight hardware queues on the tablet’s flash storage. With the block scheduler set to `none`, the tablet hung twice after heavy I/O and the watchdog reset it. |
| v9.1 | `v9.1` | Reverted to the earlier storage mode and restored `CONFIG_FUNCTION_TRACER=y` so bpfland could attach. This is Linux 7.2.12 build #7 in the [reference configuration](../config/README.md). |

The v9.1 choice illustrates the trade-off. Its pipe round trip was shorter than v9’s, its timer p99 was longer and it avoided the storage setup that had locked up. The v9.1 label identifies the revised build, without implying that every measurement improved.

## Early builds

The [early records](early.json) include the PRJC-BMQ experiment. Its fork and timer results help explain the move back to other schedulers.

| Build | getpid ns ↓ | First touch ns ↓ | Pipe µs ↓ | Fork µs ↓ | Timer p99 µs ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| baseline-10 | 256.1 | 1,841.1 | 52.82 | 4,484.2 | 1,945.4 |
| step1-turbo | 236.2 | 1,381.6 | 48.35 | 3,737.2 | 878.7 |
| step2-bore-lto | 260.9 | 1,362.9 | 41.34 | 3,696.6 | 109.3 |
| v2-fulllto-battery | 249.3 | 1,279.7 | 20.63 | 3,651.1 | 1,792.1 |
| v2-settled | 244.5 | 1,383.2 | 12.11 | 2,683.3 | 266.5 |
| v3-prjc-bmq | 509.1 | 2,321.7 | 61.47 | 5,826.6 | 3,235.6 |

## Three ways to schedule work

All [three v4 builds](v4.json) used BORE, Clang full LTO and the same tablet. Each row pairs one CPU test with one offscreen GPU test from the same build. All three CPU tests recorded the battery discharging. The timer uses two busy threads per online CPU. The GPU tests measure a heavy shader and a separate workload paced at 120 Hz.

![The 300 Hz build had shorter long timer delays and the 1000 Hz build had quicker pipe round trips.](../assets/v4.png)

| Kernel tick · preemption | Timer p99 µs ↓ | Pipe µs ↓ | Heavy FPS ↑ | Paced GPU p99 ms ↓ | SoC °C |
| --- | ---: | ---: | ---: | ---: | ---: |
| 300 Hz · full | 904.9 | 52.32 | 160.7 | 5.3 | 39.1 |
| 1000 Hz · full | 1,277.5 | 43.64 | 148.7 | 5.47 | 39.9 |
| 250 Hz · lazy | 2,342 | 43.25 | 160.6 | 5.39 | 40.3 |

The 300 and 1000 Hz builds both used full preemption. The 250 Hz build also changed to lazy preemption, so its results cannot isolate tick rate. A pipe round trip measures how quickly two processes exchange a message. The temperature is one reading from the CPU evaluation. No run here measures battery life.

The Hz labels come from the build settings. They describe the kernel tick rate, separate from the screen refresh rate. The original evaluator’s `hz` field read `SC_CLK_TCK`, a userspace clock value. It was 100 for all three builds.

## Selected builds from the second evaluation suite

![Memory copy across nine development builds](../assets/builds.png)

The [selected records](history.json) carry the original filenames. The first-touch test includes mapping and unmapping 128 MiB. The pipe test uses separate processes. The timer uses two load threads per online CPU and resets each deadline after waking.

| Build | First touch ns ↓ | Pipe µs ↓ | Futex µs ↓ | Copy MiB/s ↑ | Timer p99 µs ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| v2 | 1,015.9 | 56.01 | 62.22 | 9,244.9 | 1,391.2 |
| v4 HZ300 | 941.8 | 52.32 | 59.8 | 8,745.2 | 904.9 |
| v5 bpfland | 337.5 | 6.79 | 8.16 | 11,082.8 | 2,175.2 |
| v6 gov2 | 181.3 | 7.66 | 8.95 | 16,963.7 | 1,728.4 |
| v7 | 217.3 | 8.76 | 13.64 | 17,350.2 | 1,689.1 |
| v8 | 214.8 | 7.27 | 8.28 | 17,309.9 | 3,315.4 |
| v8 THP | 121.7 | 6.9 | 7.95 | 17,481.4 | 3,289.4 |
| v9 BORE | 121.2 | 23.37 | 51.67 | 17,247.2 | 354.1 |
| v9.1 | 123.1 | 6.88 | 11.56 | 17,218.7 | 1,734 |

## Scheduler trials

The [five presets](schedulers.json) use the second suite. Each row is one evaluation. Default bpfland had the shortest p99 in this set. The tuned profile had the shortest pipe round trip.

| Preset | Pipe µs ↓ | Futex µs ↓ | Copy MiB/s ↑ | Timer p99 µs ↓ |
| --- | ---: | ---: | ---: | ---: |
| bpfland-def | 11.73 | 8.49 | 16,632.2 | 90.4 |
| bpfland-tuned | 7.45 | 9.08 | 16,975.3 | 624.2 |
| flash-def | 20.36 | 15.06 | 16,958.1 | 1,689.2 |
| lavd-autopilot | 14.96 | 21.43 | 16,331.2 | 5,029.5 |
| lavd-perf | 26.64 | 38.48 | 12,376.8 | 6,162.6 |

## Native GPU trials

The native offscreen EGL workload and browser WebGL page use different shaders and timing loops. Compare these rows only with each other. The heavy phase used 1920 × 1200. The paced phase used 1472 × 920 with CPU load.

| Build | Heavy FPS ↑ | 1% low FPS ↑ | Paced p99 ms ↓ | Over 8.33 ms ↓ |
| --- | ---: | ---: | ---: | ---: |
| v2 | 150.3 | 109.9 | 8.39 | 3 |
| v4 HZ300 | 160.7 | 137.7 | 5.3 | 0 |
| v5 bpfland | 184.1 | 160.9 | 5.58 | 0 |
| v6 gov2 | 160.5 | 125.1 | 5.67 | 1 |
| v7 | 166.5 | 138 | 6.24 | 0 |
| v8 | 164.1 | 137.4 | 5.83 | 0 |
| v8 THP | 155.8 | 128.1 | 5.48 | 0 |
| v9 BORE | 154.4 | 129 | 6.41 | 0 |
| v9.1 | 170.5 | 147.2 | 5.69 | 0 |
