"""Render the separate on-device Linux 7.2.12 comparison from its individual runs."""
import hashlib
from statistics import median

from art import BLUE, LILAC, MINT, MUTED, WHITE, Figure
from data import DATA, METRICS, load
from report import explorer, summary, table

ROOT = DATA / 'profiles'
REFERENCE = 'config/tb373fu-v9.1.config'
WEBGL_PAGE = '[local WebGL page](../../bench/cross_os_webgl.html)'
IDS = ('arch', 'deb', 'hypernova')
NAMES = ('Arch profile', 'Debian profile', 'Hypernova')
COLORS = (BLUE, LILAC, MINT)
GROUPS = {
    'Timer': METRICS[7:12],
    'CPU and memory': METRICS[:7],
    'Storage': METRICS[12:],
    'WebGL': [('smooth_raf.fps','Light animation','fps','↑'),
              ('smooth_raf.p99_ms','Light frame interval · p99','ms','↓'),
              ('heavy_gpu.fps','Four-pass draw + readback','draws/s','↑'),
              ('heavy_gpu.p99_ms','Draw + readback · p99','ms','↓')],
}
TEMPERATURES = [('temp_start_c','Start','°C',''),('temp_end_c','End','°C','')]
NATIVE = [load(f'profiles/{p}-native.json')['runs'] for p in IDS]
WEB = [load(f'profiles/{p}-webgl.json')['webgl']['runs'] for p in IDS]
ENV = load('profiles/conditions.json')
for p, native, web in zip(IDS, NATIVE, WEB):
    assert all([row['run'] for row in batch] == [1, 2, 3] for batch in (native, web))
    assert all(row['odirect'] for row in native)
    cfg = ROOT / (p+'.config') if p != 'hypernova' else DATA.parent / REFERENCE
    assert hashlib.sha256(cfg.read_bytes()).hexdigest() == ENV[p]['config_sha256']


def samples(key):
    if '.' in key:
        phase, field = key.split('.')
        return [[r[phase][field] for r in runs] for runs in WEB]
    return [[r[key] for r in runs] for runs in NATIVE]


def leader(key, arrow):
    """Count only outright leads, using medians before display rounding."""
    values = [median(s) for s in samples(key)]
    best = {'↓': min, '↑': max}[arrow](values)
    return values.index(best) if values.count(best) == 1 else None


LEADS = {name: [leader(key, arrow) for key, _, _, arrow in fields]
         for name, fields in GROUPS.items()}
ALL = [i for group in LEADS.values() for i in group]
HYPER = IDS.index('hypernova')


def all_runs_ahead(key, arrow):
    """Check strict separation from all six measurements of the other builds."""
    runs = samples(key)
    others = [v for i, values in enumerate(runs) if i != HYPER for v in values]
    if arrow == '↓':
        return max(runs[HYPER]) < min(others)
    return min(runs[HYPER]) > max(others)


# Short labels leave room for the unit and all three measured medians.
CHART_LABELS = {
    'timer_120hz_max_us': 'Wake delay · max',
    'timer_120hz_drops_1ms': 'Over 1 ms late',
    'pf_default_ns': 'First write · default',
    'pf_nohuge_ns': 'First write · avoid THP',
    'getpid_ns': 'getpid system call',
    'rand4k_read_1t_iops': '4 KiB random read · 1T',
    'rand4k_read_8t_iops': '4 KiB random read · 8T',
    'rand4k_write_qd1_iops': '4 KiB sync write · 1T',
    'rand4k_write_8t_iops': '4 KiB sync write · 8T',
    'smooth_raf.p99_ms': 'Light frame interval · p99',
    'heavy_gpu.fps': '4-pass draw + readback',
    'heavy_gpu.p99_ms': 'Draw + readback · p99',
}


def margin(values, arrow):
    """Positive means better, relative to the better non-Hypernova median."""
    others = [val for i,val in enumerate(values) if i != HYPER]
    reference = (min if arrow == '↓' else max)(others)
    if reference == 0:
        return None
    direction = -1 if arrow == '↓' else 1
    return direction * 100 * (values[HYPER] - reference) / reference


def check(f, x, y, color):
    f.add(f'<path d="M{x-7} {y} l5 5 10 -11" fill="none" stroke="{color}" '
          'stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>')


def figure():
    top, section, row = 294, 74, 49
    bottom = top + len(GROUPS)*section + len(ALL)*row
    f = Figure(bottom+186)
    f.header('OMARCHY  /  ARM64  /  LINUX 7.2.12', 'LENOVO IDEA TAB PRO    /    TB373FU')
    f.add(f'<text x="50" y="129" font-family="Adwaita Sans,sans-serif" font-size="57" '
          f'font-weight="800" letter-spacing="-1.7" fill="{WHITE}">Hypernova led on '
          f'<tspan fill="{MINT}">{ALL.count(HYPER)} of {len(ALL)}</tspan> metrics</text>')
    f.label(53,175,'Three-run medians on one tablet. Arch and Debian profiles use selected settings on the Lenovo kernel.',23,MUTED)
    for j,i in enumerate((HYPER, IDS.index('deb'), IDS.index('arch'))):
        x = 53 + j*374
        count = ALL.count(i)
        f.label(x,228,NAMES[i],26,COLORS[i],700)
        f.label(x+345,228,f'{count} win' if count == 1 else f'{count} wins',24,WHITE,600,'end')
        f.rect(x,245,345,10,'#25344a',4)
        f.rect(x,245,345*count/len(ALL),10,COLORS[i],4)

    # Use one linear scale for both gains and losses across all rows.
    ends = (605,772,939)
    medians = {key: [median(s) for s in samples(key)]
               for fields in GROUPS.values() for key,_,_,_ in fields}
    margins = {key: margin(medians[key],arrow)
               for fields in GROUPS.values() for key,_,_,arrow in fields}
    deltas = [v for v in margins.values() if v is not None]
    scale = min(65/max([100]+deltas), 24/-min([-1]+deltas))
    y = top
    for group, fields in GROUPS.items():
        wins = LEADS[group].count(HYPER)
        f.rect(33,y,1134,56,'#1a293d',8)
        f.label(53,y+37,group,28,WHITE,750)
        f.label(433,y+36,f'{wins}/{len(fields)}',23,MINT,700,'end',True)
        for i,x in enumerate(ends):
            f.label(x,y+36,NAMES[i],22,COLORS[i],700,'end')
        f.label(1147,y+36,'Margin',22,WHITE,650,'end')
        y += section
        for j,(key,title,unit,arrow) in enumerate(fields):
            mid = y + (row-18)/2
            values = medians[key]
            best = LEADS[group][j]
            f.label(51,mid+8,arrow,24,MUTED,700)
            f.label(82,mid+8,CHART_LABELS.get(key,title),23,WHITE,550)
            f.label(433,mid+8,unit,20,MUTED,500,'end')
            precision = 0 if key == 'timer_120hz_drops_1ms' else 1 if unit == 'IOPS' else 2
            for i,(x,val) in enumerate(zip(ends,values)):
                if i == best:
                    f.rect(x-148,mid-20,158,40,COLORS[i],6,0.14)
                    check(f,x-135,mid,COLORS[i])
                f.label(x,mid+8,f'{val:,.{precision}f}',22,COLORS[i] if i==best else '#d0daea',
                        700 if i==best else 500,'end',True)
            delta = margins[key]
            color = COLORS[best] if best is not None else MUTED
            zero = 986
            f.line(zero,mid-15,zero,mid+15,'#516078',1.8)
            if delta is not None:
                length = delta*scale
                f.rect(zero+min(0,length),mid-6,abs(length),12,color,2)
            text = '—' if delta is None else f'{delta:+.1f}%'.replace('-','−')
            f.label(1147,mid+8,text,21,color,700,'end',True)
            if j+1 < len(fields):
                f.line(53,mid+row/2,1147,mid+row/2,'#1b2a3c',1)
            y += row
    f.line(53,bottom,1147,bottom)
    check(f,62,bottom+37,MINT)
    f.label(84,bottom+45,'Best median      ↓  Lower is better      ↑  Higher is better      •      Fractions count Hypernova wins.',22,WHITE,550)
    f.label(53,bottom+86,'Margin compares Hypernova with the better of the other two medians. Positive favors Hypernova.',22,MUTED)
    f.label(53,bottom+121,'“Avoid THP” requests no transparent huge pages. 1T and 8T mean one and eight threads.',22,MUTED)
    f.label(53,bottom+156,'One boot per build. Several metrics share a workload. The results describe this tablet.',22,MUTED)
    f.save('kernel-profiles')


def report():
    sections = {}
    text = [f'''# Three Omarchy kernels on one Lenovo Idea Tab Pro

[Project overview](../../README.md) · [How the builds differ](BUILDS.md) · [Inspect each run offline](compare.html) · [Test conditions](conditions.json)

**Hypernova recorded the best median on {ALL.count(HYPER)} of {len(ALL)} reported performance metrics.** All three builds booted on the same TB373FU and ran the same Omarchy installation. We applied selected Arch Linux ARM and Debian 13 backports settings to the same Linux 7.2.12 source with Lenovo drivers. The stock distribution kernels lack a required storage driver for this port.

Two historical sequential I/O measurements lack complete byte counts. [Excluding them](BUILDS.md#data-checks), Hypernova led on 17 of 20 metrics.

[![All 22 metrics. Hypernova led on 18, the Debian profile led three storage rows and the Arch profile led first writes with huge pages discouraged.](../../assets/kernel-profiles.png)](../../assets/kernel-profiles.png)

[Open the full-size chart](../../assets/kernel-profiles.png) · [Jump to the measured ranges](#timer)

The **margin** compares Hypernova with the better of the Arch and Debian medians in each row. For throughput, we report the percentage increase. For delays and late wake-ups, we report the percentage reduction. A negative number means the other profile led. The 100% reduction in late wake-ups reflects a drop from one to zero per 240 deadlines at the median.

## Best medians by category

Each performance row counts once. We compare the middle of three runs per build, favoring lower delays (↓) or higher throughput (↑). Ties give no build a lead. We use the 18 native performance metrics and two measures per WebGL phase, throughput and 99th-percentile timing. Temperature, extra browser diagnostics and the totals over 720 wake-ups are excluded.''']
    rows = [[f'[{name}](#{name.lower().replace(" ", "-")})',len(group),
             *[group.count(i) for i in range(len(IDS))]] for name,group in LEADS.items()]
    rows.append(['**Total**',len(ALL),*[f'**{ALL.count(i)}**' for i in range(len(IDS))]])
    text.append(table(['Category','Metrics',*NAMES],rows))
    separated = sum(all_runs_ahead(key,arrow) for fields in GROUPS.values()
                    for key,_,_,arrow in fields)
    text.append(f'On **{separated} of the {len(ALL)} metrics**, every Hypernova run beat all six observations from the other builds. The ranges below show where smaller differences could be lost in run-to-run variation.')
    text.append('''The **Arch profile** was fastest on the first write to fresh memory when the program asked Linux to avoid huge pages. The **Debian profile** led sequential writes and both 4 KiB random read tests. Several storage ranges overlap.

Five rows describe one timer workload, and four describe two WebGL phases. The count gives each row equal weight, regardless of the size of the difference. It cannot tell you how much faster an application will run. Each build ran on a single boot. Temperature, battery state and adaptive refresh varied, and Hypernova disabled some hardening features enabled in both other builds.

In the detailed tables, the top number is the median and the line below is the observed range. **Bold** marks the best median in each row.

## Delays over one millisecond

Four busy threads ran alongside a timer set to wake 120 times per second. Each run had 240 deadlines. The totals below add the three runs. The p99 further down is the median of the three within-run percentiles. This workload measures scheduled wake-ups, without a display or touch input.''')
    text.append(table(['Build','Run 1','Run 2','Run 3','Total over 1 ms'],
                      [[name,*vals,f'{sum(vals)} / 720'] for name,vals in zip(NAMES,samples('timer_120hz_drops_1ms'))]))
    for name,fields in {**GROUPS, 'Temperatures': TEMPERATURES}.items():
        text.append('## '+name)
        if name == 'WebGL':
            text.append(f'Chrome ran the {WEBGL_PAGE} on the Mali-G615 at 1920 × 1200. The light test measures animation callbacks. For the heavy test, the field named `fps` is 1,000 divided by the mean draw and readback time in milliseconds. It excludes waiting between callbacks. A faster draw does not guarantee more frames on screen.')
        if name == 'Temperatures':
            text.append('The native test records the hottest available CPU or DSU zone at its start and end. The first Hypernova run started at 64.2 °C. The other eight started between 47.0 and 51.2 °C.')
        rows = []
        for j,(key,title,unit,arrow) in enumerate(fields):
            best = LEADS[name][j] if arrow else None
            cells = [cell if i == best else cell.replace('**','')
                     for i,cell in enumerate(map(summary,samples(key)))]
            rows.append([f'{title} ({(unit+" "+arrow).strip()})',*cells])
        text.append(table(['Measurement',*NAMES],rows))
        if name in GROUPS:
            sections[name] = [[title,unit,arrow,NAMES,samples(key)] for key,title,unit,arrow in fields]
    text.append('''## Individual runs

The [method](../METHODS.md) describes the native workloads. The [build notes](BUILDS.md) cover test order, runtime differences and limits specific to this session. The separate [Android study](../README.md) used an earlier Hypernova run.''')
    text.append(table(['Build','Native','WebGL','Resolved config'],
                      [[name,f'[JSON]({p}-native.json)',f'[JSON]({p}-webgl.json)',
                        f'[Config](../../{REFERENCE})' if p=='hypernova' else f'[Config]({p}.config)']
                       for p,name in zip(IDS,NAMES)]))
    (ROOT/'README.md').write_text('\n\n'.join(text)+'\n')
    explorer('profiles/compare.html','Three Linux builds on one tablet',
             f'Hypernova had the best median on {ALL.count(HYPER)} of {len(ALL)} reported metrics. Arch and Debian profiles use selected settings on the Lenovo kernel. Each build ran three times on one boot. Adaptive refresh, temperature and battery state varied. Heavy WebGL counts timed draws with readback.',sections)


if __name__ == '__main__':
    figure()
    report()
