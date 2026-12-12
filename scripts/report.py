"""Generate Markdown for GitHub and two standalone, offline HTML explorers."""
import json
from statistics import median
from pathlib import Path
from data import DATA, METRICS, NAMES, FILES, HISTORY, CHROME, SECONDS, MAH, samples, fps, load


def fmt(v):
    return f'{v:,.2f}'.rstrip('0').rstrip('.')


def summary(values):
    return f'**{fmt(median(values))}**<br>{fmt(min(values))}–{fmt(max(values))}'


def table(columns, rows):
    def line(cells):
        return '| ' + ' | '.join(map(str, cells)) + ' |'
    return '\n'.join([line(columns), line(['---'] + ['---:']*(len(columns)-1)), *map(line,rows)])


def markdown():
    out = ['''# Lenovo Idea Tab Pro · benchmark record

**One TB373FU, three configurations.** Each bold number is the median of three runs. The smaller line gives the minimum and maximum. ↓ favors smaller values and ↑ favors larger ones.

The two sequential I/O rows use [historical code](profiles/BUILDS.md#data-checks) that did not verify byte counts or sync completion.

[Methods and limitations](METHODS.md) · [Kernel experiments](HISTORY.md) · [Offline comparison](cross-os-benchmark-v0-v9-android.html)

Linux v0 is the original Omarchy port. Hypernova v9.1 is the tuned Omarchy build. The [experiment numbers](HISTORY.md#build-labels) are separate from the Linux version and the local build number after `#`. The [three Linux profiles](profiles/README.md) were tested in a separate session.

| System | Kernel | I/O path | Power at start |
| --- | --- | --- | --- |
| [Linux v0](cross-os-omarchy-v0-build10.json) | 7.2.12 #10 | Btrfs | Unrecorded |
| [Android 16](cross-os-android.json) | 6.1.138 · ZUI 17.5 | F2FS | Charging at 24% |
| [Hypernova v9.1](cross-os-omarchy-v9.1-hypernova.json) | 7.2.12 #7 | Btrfs | Unrecorded |''']
    for name, metrics, image, alt in [
        ('CPU and memory', METRICS[:7], 'first-touch', 'First writes with default memory policy and with huge pages discouraged'),
        ('Timer behavior', METRICS[7:12], 'wake-ups', 'Wake-up delay and aggregate counts over one millisecond late'),
        ('Storage', METRICS[12:], 'storage', 'One-thread random reads and synchronous writes favor different systems'),
    ]:
        out.append('## ' + name)
        out.append(f'![{alt}](../assets/{image}.png)')
        rows = [[f'{title} ({unit} {arrow})', *map(summary, samples(key))] for key,title,unit,arrow in metrics]
        out.append(table(['Test', *NAMES], rows))
    out.append('''## Chrome

![Three heavy WebGL runs in test order](../assets/webgl.png)

The [Android runner log](android-webgl.log) preserves FPS for both phases. The [Hypernova export](chrome-bench-omarchy-v9.1.json) also includes frame times and Speedometer. The v0 run timed out. Android could not load Speedometer.''')
    rows = []
    for name, series in [('Smooth rAF · FPS ↑',fps('smooth_raf')), ('Heavy WebGL · FPS ↑',fps('heavy_gpu'))]:
        rows.append([name, *map(summary,series)])
    rows.append(['Speedometer 3.1 ↑', 'Unavailable', summary(CHROME['speedometer31']['runs'])])
    out.append(table(['Test', *NAMES[1:]], rows))
    out.append('## Temperature and sleep')
    out.append('Start → end readings in °C for each C run. These sample the hottest available CPU or DSU zone at two points. Android returned no readable temperatures.')
    rows = []
    for i in (0,2):
        rows.append([NAMES[i], *[f"{r['temp_start_c']} → {r['temp_end_c']}" for r in load(FILES[i])['runs']]])
    out.append(table(['System','Run 1','Run 2','Run 3'],rows))
    out.append(f'The [sleep log](sleep-meter.log) records {MAH} mAh over {SECONDS:,} s with the battery discharging at both ends. This gives **{MAH*3600/SECONDS:.1f} mA** on Hypernova for that interval. The [two unplugged Android runs](battery/README.md) recorded screen-off time, but their charge counters stayed flat. The [earlier attempt](android-standby-excluded.json) included USB charging. We report no Android standby current or battery-life ranking. [Read the measurement limits](METHODS.md#standby-measurement).')
    out.append('Rebuild this report with `python3 scripts/report.py` from the repository root.')
    (DATA/'README.md').write_text('\n\n'.join(out)+'\n')


def history():
    early = load('early.json')
    sched = load('schedulers.json')
    v4 = load('v4.json')
    out = ['''# Kernel experiments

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

The [early records](early.json) include the PRJC-BMQ experiment. Its fork and timer results help explain the move back to other schedulers.''']
    out.append(table(['Build','getpid ns ↓','First touch ns ↓','Pipe µs ↓','Fork µs ↓','Timer p99 µs ↓'],
                     [[r['build'],fmt(r['syscall_getpid_ns']),fmt(r['pagefault_4k_ns']),fmt(r['pipe_ipc_us']),fmt(r['fork_exit_us']),fmt(r['frame_120hz_loaded']['p99_us'])] for r in early]))
    out.append('''## Three ways to schedule work

All [three v4 builds](v4.json) used BORE, Clang full LTO and the same tablet. Each row pairs one CPU test with one offscreen GPU test from the same build. All three CPU tests recorded the battery discharging. The timer uses two busy threads per online CPU. The GPU tests measure a heavy shader and a separate workload paced at 120 Hz.

![The 300 Hz build had shorter long timer delays and the 1000 Hz build had quicker pipe round trips.](../assets/v4.png)''')
    out.append(table(['Kernel tick · preemption','Timer p99 µs ↓','Pipe µs ↓','Heavy FPS ↑','Paced GPU p99 ms ↓','SoC °C'],
                     [[r['build'],fmt(r['frame_120hz_2xload']['p99_us']),fmt(r['c_pipe_ipc_us']),
                       fmt(r['heavy_1920x1200']['fps']),fmt(r['paced_120hz_loaded']['p99_ms']),
                       fmt(r['power']['soc_temp_c'])] for r in v4]))
    out.append('''The 300 and 1000 Hz builds both used full preemption. The 250 Hz build also changed to lazy preemption, so its results cannot isolate tick rate. A pipe round trip measures how quickly two processes exchange a message. The temperature is one reading from the CPU evaluation. No run here measures battery life.

The Hz labels come from the build settings. They describe the kernel tick rate, separate from the screen refresh rate. The original evaluator’s `hz` field read `SC_CLK_TCK`, a userspace clock value. It was 100 for all three builds.''')
    out.append('''## Selected builds from the second evaluation suite

![Memory copy across nine development builds](../assets/builds.png)

The [selected records](history.json) carry the original filenames. The first-touch test includes mapping and unmapping 128 MiB. The pipe test uses separate processes. The timer uses two load threads per online CPU and resets each deadline after waking.''')
    out.append(table(['Build','First touch ns ↓','Pipe µs ↓','Futex µs ↓','Copy MiB/s ↑','Timer p99 µs ↓'],
        [[r['build'],fmt(r['c_pagefault_4k_ns']),fmt(r['c_pipe_ipc_us']),fmt(r['c_futex_wake_us']),fmt(r['memcpy_bw_mb_s']),fmt(r['frame_120hz_2xload']['p99_us'])] for r in HISTORY]))
    out.append('''## Scheduler trials

The [five presets](schedulers.json) use the second suite. Each row is one evaluation. Default bpfland had the shortest p99 in this set. The tuned profile had the shortest pipe round trip.''')
    out.append(table(['Preset','Pipe µs ↓','Futex µs ↓','Copy MiB/s ↑','Timer p99 µs ↓'],
        [[r['build'].removeprefix('sched-'),fmt(r['c_pipe_ipc_us']),fmt(r['c_futex_wake_us']),fmt(r['memcpy_bw_mb_s']),fmt(r['frame_120hz_2xload']['p99_us'])] for r in sched]))
    out.append('''## Native GPU trials

The native offscreen EGL workload and browser WebGL page use different shaders and timing loops. Compare these rows only with each other. The heavy phase used 1920 × 1200. The paced phase used 1472 × 920 with CPU load.''')
    out.append(table(['Build','Heavy FPS ↑','1% low FPS ↑','Paced p99 ms ↓','Over 8.33 ms ↓'],
        [[r['build'],fmt(r['heavy_1920x1200']['fps']),fmt(r['heavy_1920x1200']['low_1pct_fps']),fmt(r['paced_120hz_loaded']['p99_ms']),r['paced_120hz_loaded']['missed_120hz']] for r in HISTORY]))
    (DATA/'HISTORY.md').write_text('\n\n'.join(out)+'\n')


def explorer(file, title, note, sections):
    page = (Path(__file__).parent/'explorer.html.in').read_text()
    data = json.dumps(sections,ensure_ascii=False).replace('<','\\u003c')
    (DATA/file).write_text(page.replace('@TITLE@',title).replace('@NOTE@',note).replace('@SERIES@',data))


def interactive():
    native = [[title,unit,arrow,NAMES,samples(key)] for key,title,unit,arrow in METRICS]
    web = [[title,'FPS','↑',NAMES[1:],fps(key)] for title,key in [('Smooth rAF','smooth_raf'),('Heavy WebGL','heavy_gpu')]]
    explorer('cross-os-benchmark-v0-v9-android.html', 'One tablet, three configurations',
             'Linux v0 and Hypernova are the original and tuned Omarchy builds. Compare medians or select a run. Android was charging. Linux power state was unrecorded. Filesystems and software differ. Chrome on v0 timed out.',
             {'Timer':native[7:12], 'CPU and memory':native[:7], 'Storage':native[12:], 'WebGL':web})
    sections = {}
    for title,rows,fields in [
        ('Early builds',load('early.json'), [('First touch','ns','↓','pagefault_4k_ns'),('Fork','µs','↓','fork_exit_us'),('Pipe','µs','↓','pipe_ipc_us'),('Timer p99','µs','↓','frame_120hz_loaded.p99_us')]),
        ('v4 kernel tick and preemption',load('v4.json'), [('Timer p99','µs','↓','frame_120hz_2xload.p99_us'),('Pipe round trip','µs','↓','c_pipe_ipc_us'),('Heavy GPU','FPS','↑','heavy_1920x1200.fps'),('Paced GPU p99','ms','↓','paced_120hz_loaded.p99_ms')]),
        ('Later builds',HISTORY,[('Memory copy','MiB/s','↑','memcpy_bw_mb_s'),('First touch','ns','↓','c_pagefault_4k_ns'),('Pipe','µs','↓','c_pipe_ipc_us'),('Timer p99','µs','↓','frame_120hz_2xload.p99_us')]),
        ('Schedulers',load('schedulers.json'),[('Timer p99','µs','↓','frame_120hz_2xload.p99_us'),('Pipe','µs','↓','c_pipe_ipc_us'),('Futex','µs','↓','c_futex_wake_us')]),
        ('Native GPU',HISTORY,[('Heavy','FPS','↑','heavy_1920x1200.fps'),('1% low','FPS','↑','heavy_1920x1200.low_1pct_fps'),('Paced p99','ms','↓','paced_120hz_loaded.p99_ms')])]:
        sections[title] = []
        for name,unit,direction,key in fields:
            values = []
            for row in rows:
                v = row
                for k in key.split('.'):
                    v = v[k]
                values.append([v])
            sections[title].append([name,unit,direction,[r['build'] for r in rows],values])
    explorer('kernel-evolution-v0-to-v9.html','Kernel experiments',
             'One evaluation per entry. Compare within each group. Early and later tests use different harnesses. Native GPU figures are separate from Chrome.',sections)


if __name__ == '__main__':
    markdown()
    history()
    interactive()
