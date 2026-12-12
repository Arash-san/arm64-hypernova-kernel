"""Inputs for the checked-in figures and tables. Always compute from individual runs."""
import json
import re
from statistics import median
from art import ROOT

DATA = ROOT / 'results'
NAMES = ['Linux v0', 'Android 16', 'Hypernova']
FILES = ['cross-os-omarchy-v0-build10.json', 'cross-os-android.json', 'cross-os-omarchy-v9.1-hypernova.json']


def load(name):
    return json.loads((DATA / name).read_text())


RUNS = [load(name)['runs'] for name in FILES]
for rows in RUNS:
    assert [r['run'] for r in rows] == [1, 2, 3]
    assert all(r['odirect'] for r in rows)
HISTORY = load('history.json')
CHROME = load('chrome-bench-omarchy-v9.1.json')
LOG = (DATA / 'android-webgl.log').read_text()
SLEEP = (DATA / 'sleep-meter.log').read_text()
SECONDS, MAH = map(int, re.search(r'slept=(\d+)s used=(\d+)mAh', SLEEP).groups())


def fps(phase):
    log_key = {'smooth_raf': 'smooth', 'heavy_gpu': 'heavy'}[phase]
    android = re.search(log_key + r'=([\d./]+)fps', LOG).group(1)
    series = [list(map(float, android.split('/'))), [r[phase]['fps'] for r in CHROME['webgl']['runs']]]
    assert all(len(s) == 3 for s in series)
    return series


def samples(key):
    return [[r[key] for r in rows] for rows in RUNS]


def medians(key):
    return [median(s) for s in samples(key)]


METRICS = [
    ('getpid_ns', 'getpid', 'ns', '↓'),
    ('pf_default_ns', 'First touch · default', 'ns/4 KiB', '↓'),
    ('pf_nohuge_ns', 'First touch · NOHUGEPAGE', 'ns/4 KiB', '↓'),
    ('pipe_ipc_us', 'Pipe round trip', 'µs', '↓'),
    ('futex_us', 'Futex round trip', 'µs', '↓'),
    ('fork_exit_us', 'Fork, exit and wait', 'µs', '↓'),
    ('memcpy_mbs', 'Memory copy', 'MiB/s', '↑'),
    ('timer_120hz_p50_us', 'Wake delay · p50', 'µs', '↓'),
    ('timer_120hz_p95_us', 'Wake delay · p95', 'µs', '↓'),
    ('timer_120hz_p99_us', 'Wake delay · p99', 'µs', '↓'),
    ('timer_120hz_max_us', 'Wake delay · maximum', 'µs', '↓'),
    ('timer_120hz_drops_1ms', 'Wake-ups over 1 ms late', 'per 240', '↓'),
    ('seq_read_mbs', 'Sequential read', 'MiB/s', '↑'),
    ('seq_write_mbs', 'Sequential write', 'MiB/s', '↑'),
    ('rand4k_read_1t_iops', '4 KiB read · 1 thread', 'IOPS', '↑'),
    ('rand4k_read_8t_iops', '4 KiB read · 8 threads', 'IOPS', '↑'),
    ('rand4k_write_qd1_iops', '4 KiB sync write · 1 thread', 'IOPS', '↑'),
    ('rand4k_write_8t_iops', '4 KiB sync write · 8 threads', 'IOPS', '↑'),
]
