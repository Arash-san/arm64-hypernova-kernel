"""Render the publication figures from the local benchmark archive."""
from art import Figure, WHITE, MUTED, MINT, GOLD, BLUE, LILAC
from data import NAMES, HISTORY, fps, samples, medians, load

COLORS = [BLUE, GOLD, MINT]


def timer():
    typical = medians('timer_120hz_p50_us')
    late = medians('timer_120hz_p99_us')
    counts = list(map(sum, samples('timer_120hz_drops_1ms')))
    f = Figure(578)
    f.header('LENOVO IDEA TAB PRO', '120 Hz TIMER    /    4 BUSY THREADS')
    f.label(49, 149, 'Wake-up delay under load', 61, WHITE, 800, space=-2)
    f.label(53, 200, '720 wake-ups per system   •   lower is better in every column', 27, MUTED)
    f.line(53, 236, 1147, 236)
    f.label(54, 280, 'SYSTEM', 20, MUTED, mono=True, space=1)
    f.label(390, 280, 'TYPICAL (P50)', 20, MUTED, 500, 'end', True)
    f.label(446, 280, '99TH PERCENTILE (P99)', 20, MUTED, mono=True, space=1)
    f.label(1147, 280, 'OVER 1 ms LATE', 20, MUTED, 500, 'end', True, 1)
    for i,(name,c,p50,p99,n) in enumerate(zip(NAMES,COLORS,typical,late,counts)):
        y = 331+73*i
        f.label(54,y+10,name,30,c,700)
        f.label(390,y+10,f'{p50/1000:.3f} ms',28,WHITE,600,'end',True)
        f.rect(446,y-14,318,28,'#1c2b40',4)
        f.rect(446,y-14,318*p99/7500,28,c,4)
        f.label(933,y+10,f'{p99/1000:.3f} ms',28,WHITE,600,'end',True)
        f.label(1147,y+10,f'{n} / 720',29,c,700,'end',True)
    f.line(53,514,1147,514)
    f.label(54,554,'Each delay is the median of three runs. Counts sum all three runs.',23,MUTED)
    f.save('wake-ups')


def memory():
    f = Figure(568, BLUE)
    f.header('HYPERNOVA  /  ARM64', 'TB373FU    •    3 RUNS PER SYSTEM', BLUE)
    f.label(49,145,'The cost of first touch',64,WHITE,800,space=-2)
    f.label(53,196,'Nanoseconds per write at 4 KiB intervals   •   median   •   lower is better',26,MUTED)
    f.line(53,232,1147,232)
    for col,(key,name) in enumerate([('pf_default_ns','OS default'),('pf_nohuge_ns','MADV_NOHUGEPAGE')]):
        x = 275+457*col
        f.label(x,285,name,26,WHITE,650,mono=bool(col))
        for i,(label,c,val) in enumerate(zip(NAMES,COLORS,medians(key))):
            y = 340+73*i
            if not col:
                f.label(54,y+9,label,30,c,700)
            f.rect(x,y-14,300,28,'#1c2b40',4)
            f.rect(x,y-14,val*.30,28,c,4)
            f.label(x+412,y+9,f'{val:.1f}',28,c,650,'end',True)
    f.label(54,543,'Both scales start at 0 and end at 1,000 ns. The second pass requests no huge pages.',21,MUTED)
    f.save('first-touch')


def storage():
    f = Figure(490)
    f.header('4 KiB RANDOM I/O','MEDIAN IOPS    /    HIGHER IS BETTER')
    for col,(key,name) in enumerate([('rand4k_read_1t_iops','Read'),('rand4k_write_qd1_iops','Synchronous write')]):
        x = 272+456*col
        f.label(x,147,name,32,WHITE,700)
        for i,(label,c,v) in enumerate(zip(NAMES,COLORS,medians(key))):
            y = 210+79*i
            if not col:
                f.label(54,y+9,label,30,c,700)
            f.rect(x,y-15,284,30,'#1c2b40',4)
            f.rect(x,y-15,284*v/21000,30,c,3)
            f.label(x+419,y+9,f'{v:,.0f}',28,c,650,'end',True)
    f.line(53,418,1147,418)
    f.label(54,463,'One thread   /   Same scale, 0 to 21,000 IOPS   /   Btrfs on Linux, F2FS on Android',22,MUTED)
    f.save('storage')


def browser():
    f = Figure(496,GOLD)
    f.header('CHROME  /  WEBGL 2','1920 × 1200    •    FOUR PASSES',GOLD)
    f.label(52,126,'Heavy shader workload',44,WHITE,750,space=-1.2)
    f.label(1147,124,'Frames per second',25,MUTED,500,'end')
    for v in [0,10,20,30,40,50]:
        y = 431-5.1*v
        f.line(120,y,864,y)
        f.label(94,y+7,v,21,MUTED,500,'end',True)
    for j in range(3):
        f.label(170+j*335,473,f'RUN 0{j+1}',21,MUTED,500,'middle',True)
    for i,(vals,c,label) in enumerate(zip(fps('heavy_gpu'),COLORS[1:],NAMES[1:])):
        pts = [(170+j*335,431-5.1*v) for j,v in enumerate(vals)]
        for start,end in zip(pts,pts[1:]):
            f.line(*start,*end,c,5)
        for j,((x,y),v) in enumerate(zip(pts,vals)):
            f.dot(x,y,12,'#0a1120')
            f.dot(x,y,8,c)
            f.label(x,y+(-19 if (i == 0 and j < 2) or (i == 1 and j == 2) else 38),f'{v:.2f}',24,c,700,'middle',True)
        f.label(900,pts[-1][1]+8,label,27,c,700)
    f.save('webgl')


def history():
    f = Figure(505,LILAC)
    f.header('KERNEL DEVELOPMENT', 'SINGLE EVALUATIONS   /   TB373FU',LILAC)
    f.label(52,130,'Memory copy across builds',46,WHITE,750,space=-1.5)
    f.label(1148,128,'MiB/s',25,MUTED,500,'end')
    labels = ['v2','v4','v5','v6','v7','v8','v8 THP','v9','v9.1']
    assert len(labels) == len(HISTORY)
    for v in [0,5000,10000,15000,20000]:
        y = 416-v*.0116
        f.line(153,y,1147,y)
        f.label(134,y+6,f'{v:,}',19,MUTED,500,'end',True)
    for i,(row,label) in enumerate(zip(HISTORY,labels)):
        x = 210+i*110
        v = row['memcpy_bw_mb_s']
        h = v*.0116
        c = LILAC if i<8 else MINT
        f.rect(x-29,416-h,58,h,c,3)
        f.label(x,402-h,f'{v:,.0f}',20,c,600,'middle',True)
        f.label(x,462,label,22,WHITE,600,'middle')
    f.save('builds')


def tick_trials():
    rows = load('v4.json')
    f = Figure(536, LILAC)
    f.header('OMARCHY  /  V4 TRIALS', 'TB373FU    /    ONE RUN PER BUILD', LILAC)
    f.label(50,132,'Does a faster kernel tick help?',50,WHITE,750,space=-1.5)
    f.label(53,184,'Microseconds   •   lower is better   •   compare within each column',26,MUTED)
    f.line(53,215,1147,215)
    f.label(54,266,'Tick / preemption',24,MUTED,600)
    for x,heading,values,limit,color,decimals in [
        (322,'Timer delay (p99)',[r['frame_120hz_2xload']['p99_us'] for r in rows],2500,BLUE,1),
        (775,'Pipe round trip',[r['c_pipe_ipc_us'] for r in rows],60,MINT,2),
    ]:
        f.label(x,266,heading,27,color,700)
        for i,(row,v) in enumerate(zip(rows,values)):
            y = 320+i*65
            if x == 322:
                f.label(54,y+9,row['build'],27,WHITE,600)
            f.rect(x,y-13,250,26,'#1c2b40',4)
            f.rect(x,y-13,250*v/limit,26,color,4)
            f.label(x+372,y+9,f'{v:,.{decimals}f}',26,WHITE,600,'end',True)
    f.label(54,510,'Same BORE patch on all three builds. The 250 Hz trial also changes preemption.',22,MUTED)
    f.save('v4')


if __name__ == '__main__':
    timer()
    memory()
    storage()
    browser()
    history()
    tick_trials()
