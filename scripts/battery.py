"""Build the Android battery report directly from the two on-device captures."""
import configparser
import csv
import json
from statistics import median

from art import Figure, MINT, GOLD, MUTED, WHITE
from data import DATA, MAH, SECONDS

ROOT = DATA / 'battery'
CASES = [('pilot', 'Pilot', MINT), ('hour', 'Longer run', GOLD)]


def observe(case):
    rows = [json.loads(s) for s in (ROOT / f'{case}-usb.jsonl').read_text().splitlines()]
    assert len(rows) == 13 and all(r['usb_powered'] for r in rows)
    points = [(r['seconds']-rows[0]['seconds'], r['battery_mm8013']['current_now']/1000)
              for r in rows]
    assert all(4 < b[0]-a[0] < 6 for a,b in zip(points, points[1:]))
    assert all(r['framework_uah'] == 102_000*r['percent'] for r in rows)
    data = configparser.ConfigParser()
    data.read_string('[session]\n' + (ROOT / f'{case}-standby.txt').read_text())
    a, b = data['start'], data['end']
    assert b['complete'] == 'yes'
    for sample in (a,b):
        assert sample['status'] == '3' and sample['scale'] == '100'
        assert all(sample[name+'_powered'] == 'false' for name in ('usb','ac','wireless','dock'))
        assert sample.getint('counter_uah') == sample.getint('zui_charge_counter') == 102_000*sample.getint('level')
    assert a['counter_uah'] == b['counter_uah']
    def dt(key):
        return (b.getint(key+'_ms')-a.getint(key+'_ms'))/1000
    elapsed, off, awake = dt('elapsed'), dt('screen_off'), dt('screen_off_awake')
    assert abs(elapsed - dt('battery')) < 1 and abs(b.getint('uptime_s')-a.getint('uptime_s')-elapsed)<2
    assert 0 <= awake <= off <= elapsed and elapsed-off < 3
    return dict(points=points, elapsed=elapsed, off=off, awake=awake, suspended=100*(off-awake)/off,
                level=a.getint('level'), charge=a.getint('counter_uah')/1000,
                voltages=[r['battery_mm8013']['voltage_now']/1000 for r in rows])


def clock(seconds):
    m, s = divmod(round(seconds), 60)
    return f'{m} min {s:02d} s'


def chart(runs):
    f = Figure(862)
    f.header('ANDROID 16  /  BATTERY', 'LENOVO IDEA TAB PRO    /    TB373FU')
    f.label(50,127,'Battery current with USB connected',51,WHITE,800,space=-1.4)
    f.label(54,171,'Current in mA   •   13 readings in 60 seconds   •   Positive values mean net charging',25,MUTED)
    x = lambda t: 135 + 998*t/60
    y = lambda ma: 435 - ma*0.088
    for ma in (2000,1000,0,-1000):
        f.label(118,y(ma)+7,f'{ma:,}',21,MUTED,500,'end',True)
        f.line(135,y(ma),1141,y(ma),'#7386a6' if ma==0 else '#29364d',1.8)
    for t in range(0,61,10):
        f.label(x(t),557,f'{t} s',20,MUTED,500,'middle',True)
    for j,(case,name,color) in enumerate(CASES):
        start = 61+516*j
        points = runs[case]['points']
        f.dot(start,215,7,color)
        f.label(start+18,222,f'{name}  ·  {median(v for _,v in points):,.0f} mA median',24,color,650)
        for (t,v),(t2,v2) in zip(points,points[1:]):
            f.line(x(t),y(v),x(t2),y(v2),color,3)
        for t,v in points:
            assert -1000 <= v <= 2130
            f.dot(x(t),y(v),6,color)
    f.line(53,584,1147,584)
    f.label(53,632,'Time suspended while unplugged',33,WHITE,700)
    f.label(1147,630,'Share of screen-off time',22,MUTED,500,'end')
    for j,(case,name,color) in enumerate(CASES):
        mid = 682+48*j
        r = runs[case]
        f.label(54,mid+7,name,23,color,650)
        f.label(354,mid+7,clock(r['off']),21,MUTED,500,'end',True)
        f.rect(382,mid-10,633,20,'#28354a',4)
        f.rect(382,mid-10,633*r['suspended']/100,20,color,4)
        f.label(1147,mid+8,f"{r['suspended']:.1f}%",26,WHITE,650,'end',True)
    f.label(54,795,'Both unplugged runs showed a flat charge counter. We could not measure standby drain.',23,WHITE)
    f.label(54,831,'Suspended time is estimated from Android BatteryStats. It does not measure energy use.',22,MUTED)
    f.save('android-battery')


def report(runs):
    with (ROOT/'hour-trace.csv').open() as stream:
        trace = list(csv.DictReader(stream))
    assert all(r['status']=='Discharging' and r['charger_online']=='0' and
               int(r['charge_uah']) == runs['hour']['charge']*1000 for r in trace)
    times = [float(r['uptime_s']) for r in trace]
    gap = max(b-a for a,b in zip(times,times[1:]))
    lines = ['''# Android battery measurements

[Main results](../README.md) · [Device and kernel](android.json) · [Test conditions](../METHODS.md#standby-measurement)

Two sessions on the same Lenovo Idea Tab Pro each captured one minute of USB charging followed by an unplugged screen-off interval. We measured the current at the battery. The laptop port also powers the running tablet, so the port's output can differ from the battery reading.

![Battery current on USB and the share of screen-off time spent suspended during each unplugged interval](../../assets/android-battery.png)

## With USB connected

Each row summarizes 13 samples about five seconds apart. We used the Android `battery_mm8013` gauge and divided `current_now` in µA by 1,000. Negative samples mean the battery was supplying current at that instant even though USB was connected.

| USB samples | Duration | Median current | Observed range | Median battery voltage |
| --- | ---: | ---: | ---: | ---: |''']
    for case,name,_ in CASES:
        r = runs[case]
        current = [v for _,v in r['points']]
        lines.append(f"| [{name}]({case}-usb.jsonl) | {r['points'][-1][0]:.3f} s | {median(current):,.0f} mA | {min(current):,.0f} to {max(current):,.0f} mA | {median(r['voltages']):,.0f} mV |")
    lines.append('''
## Unplugged standby

The on-device logger captured both endpoints with all power inputs off. Android reported the full interval on battery. We subtracted screen-off uptime from screen-off elapsed time using the [BatteryStats battery fields](https://developer.android.com/tools/dumpsys) and divided by screen-off time to estimate the suspended fraction.

| Endpoint logs | On battery | Screen off | Awake with screen off | Suspended | Charge at both ends |
| --- | ---: | ---: | ---: | ---: | ---: |''')
    for case,name,_ in CASES:
        r = runs[case]
        lines.append(f"| [{name}]({case}-standby.txt) | {r['elapsed']:,.3f} s | {r['off']:,.3f} s | {r['awake']:.3f} s | {r['suspended']:.1f}% | {r['level']}% · {r['charge']:,.0f} mAh |")
    lines.append(f'''
In these recordings the charge counter tracked the displayed percentage in steps of 102 mAh. Neither interval crossed a step. **Android standby drain remains unmeasured.** The [longer trace](hour-trace.csv) has {len(trace)} samples, with gaps up to {gap:.1f} seconds while the logger could not run. Averaging the available current samples would overrepresent awake periods.

In a separate [Hypernova suspend observation](../sleep-meter.log), the gauge recorded {MAH} mAh over {SECONDS:,} seconds, or {MAH*3600/SECONDS:.1f} mA. That entire change is smaller than one observed Android step. Comparing the systems would require a finer charge measurement or multiple matched intervals long enough to cross several steps.

The [earlier attempt](../android-standby-excluded.json) sampled across USB connection changes and remains excluded. The two captures here are independent of the CPU, storage and WebGL performance tests.
''')
    (ROOT/'README.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    runs = {case: observe(case) for case,_,_ in CASES}
    chart(runs)
    report(runs)
