/*
 * cross_os_bench.c — Static ARM64 C benchmark suite
 * Runs identically on Omarchy Linux (slot b) and Stock Android (/data/local/tmp, slot a).
 *
 * Build (static ARM64 ELF, zero shared-lib dependencies):
 *   gcc -static -O2 -march=armv8.5-a+lse -mtune=cortex-a715 -pthread \
 *       cross_os_bench.c -o cross_os_bench -lm
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <linux/futex.h>
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static inline uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    return (da > db) - (da < db);
}

static double pct(double *arr, int n, double p) {
    if (n <= 0) return 0.0;
    double idx = (p / 100.0) * (n - 1);
    int lo = (int)idx;
    int hi = lo + 1 < n ? lo + 1 : lo;
    double frac = idx - lo;
    return arr[lo] * (1.0 - frac) + arr[hi] * frac;
}

static double read_max_cpu_temp_c(void) {
    double max_c = -1.0;
    char path[128], buf[64];
    for (int i = 0; i < 64; i++) {
        snprintf(path, sizeof(path), "/sys/class/thermal/thermal_zone%d/type", i);
        FILE *ft = fopen(path, "r");
        if (!ft) continue;
        bool is_cpu = false;
        if (fgets(buf, sizeof(buf), ft)) {
            if (strstr(buf, "cpu") || strstr(buf, "CPU") || strstr(buf, "dsu"))
                is_cpu = true;
        }
        fclose(ft);
        if (!is_cpu) continue;
        snprintf(path, sizeof(path), "/sys/class/thermal/thermal_zone%d/temp", i);
        FILE *f = fopen(path, "r");
        if (!f) continue;
        long val = 0;
        if (fscanf(f, "%ld", &val) == 1 && val > 1000 && val < 150000) {
            double c = val / 1000.0;
            if (c > max_c) max_c = c;
        }
        fclose(f);
    }
    return max_c;
}

static void read_first_line(const char *path, char *out, size_t sz) {
    out[0] = '\0';
    FILE *f = fopen(path, "r");
    if (!f) return;
    if (fgets(out, (int)sz, f)) {
        char *nl = strchr(out, '\n');
        if (nl) *nl = '\0';
    }
    fclose(f);
}

/* 1. Raw getpid syscall latency (ns) */
static double bench_getpid_ns(void) {
    const int iters = 500000;
    for (int i = 0; i < 10000; i++) syscall(SYS_getpid);
    uint64_t t0 = now_ns();
    for (int i = 0; i < iters; i++) syscall(SYS_getpid);
    uint64_t t1 = now_ns();
    return (double)(t1 - t0) / (double)iters;
}

/* 2. 4K Anonymous Page Fault latency (ns per 4K page) */
static double bench_page_fault_ns(bool disable_thp) {
    const size_t sz = 64ULL * 1024 * 1024;
    const size_t pages = sz / 4096;
    const int rounds = 8;
    uint64_t total_ns = 0;
    for (int r = 0; r < rounds; r++) {
        uint8_t *p = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (p == MAP_FAILED) return -1.0;
#ifdef MADV_NOHUGEPAGE
        if (disable_thp) madvise(p, sz, MADV_NOHUGEPAGE);
#endif
        uint64_t t0 = now_ns();
        for (size_t i = 0; i < pages; i++) {
            p[i * 4096] = (uint8_t)i;
        }
        uint64_t t1 = now_ns();
        total_ns += (t1 - t0);
        munmap(p, sz);
    }
    return (double)total_ns / (double)(pages * rounds);
}

/* 3. Pipe IPC ping-pong latency (us per round-trip) */
struct pipe_ctx {
    int p2c[2];
    int c2p[2];
    int iters;
};
static void *pipe_worker(void *arg) {
    struct pipe_ctx *c = arg;
    char b = 0;
    for (int i = 0; i < c->iters; i++) {
        if (read(c->p2c[0], &b, 1) != 1) break;
        if (write(c->c2p[1], &b, 1) != 1) break;
    }
    return NULL;
}
static double bench_pipe_ipc_us(void) {
    struct pipe_ctx c = { .iters = 20000 };
    if (pipe(c.p2c) != 0 || pipe(c.c2p) != 0) return -1.0;
    pthread_t th;
    pthread_create(&th, NULL, pipe_worker, &c);
    char b = 1;
    uint64_t t0 = now_ns();
    for (int i = 0; i < c.iters; i++) {
        if (write(c.p2c[1], &b, 1) != 1) break;
        if (read(c.c2p[0], &b, 1) != 1) break;
    }
    uint64_t t1 = now_ns();
    pthread_join(th, NULL);
    close(c.p2c[0]); close(c.p2c[1]);
    close(c.c2p[0]); close(c.c2p[1]);
    return ((double)(t1 - t0) / (double)c.iters) / 1000.0;
}

/* 4. Futex wake/wait handoff latency (us per round-trip) */
struct futex_ctx {
    _Atomic uint32_t turn;
    int iters;
};
static void *futex_worker(void *arg) {
    struct futex_ctx *c = arg;
    for (int i = 0; i < c->iters; i++) {
        while (atomic_load_explicit(&c->turn, memory_order_acquire) == 0) {
            syscall(SYS_futex, &c->turn, FUTEX_WAIT_PRIVATE, 0, NULL, NULL, 0);
        }
        atomic_store_explicit(&c->turn, 0, memory_order_release);
        syscall(SYS_futex, &c->turn, FUTEX_WAKE_PRIVATE, 1, NULL, NULL, 0);
    }
    return NULL;
}
static double bench_futex_us(void) {
    struct futex_ctx c = { .turn = 0, .iters = 20000 };
    pthread_t th;
    pthread_create(&th, NULL, futex_worker, &c);
    uint64_t t0 = now_ns();
    for (int i = 0; i < c.iters; i++) {
        atomic_store_explicit(&c.turn, 1, memory_order_release);
        syscall(SYS_futex, &c.turn, FUTEX_WAKE_PRIVATE, 1, NULL, NULL, 0);
        while (atomic_load_explicit(&c.turn, memory_order_acquire) == 1) {
            syscall(SYS_futex, &c.turn, FUTEX_WAIT_PRIVATE, 1, NULL, NULL, 0);
        }
    }
    uint64_t t1 = now_ns();
    pthread_join(th, NULL);
    return ((double)(t1 - t0) / (double)c.iters) / 1000.0;
}

/* 5. fork + _exit + waitpid latency (us) */
static double bench_fork_exit_us(void) {
    const int iters = 400;
    uint64_t t0 = now_ns();
    for (int i = 0; i < iters; i++) {
        pid_t pid = fork();
        if (pid == 0) {
            _exit(0);
        } else if (pid > 0) {
            int st = 0;
            waitpid(pid, &st, 0);
        } else {
            return -1.0;
        }
    }
    uint64_t t1 = now_ns();
    return ((double)(t1 - t0) / (double)iters) / 1000.0;
}

/* 6. LPDDR5X memcpy bandwidth (MB/s, 64MB x 32 = 2GB) */
static double bench_memcpy_mbs(void) {
    const size_t sz = 64ULL * 1024 * 1024;
    const int reps = 32;
    void *src = NULL, *dst = NULL;
    if (posix_memalign(&src, 4096, sz) != 0 || posix_memalign(&dst, 4096, sz) != 0)
        return -1.0;
    memset(src, 0x5a, sz);
    memset(dst, 0xa5, sz);
    void *(*volatile do_memcpy)(void *, const void *, size_t) = memcpy;
    /* Warmup */
    do_memcpy(dst, src, sz);
    uint64_t t0 = now_ns();
    for (int r = 0; r < reps; r++) {
        ((volatile uint8_t *)src)[r & 4095] = (uint8_t)r;
        do_memcpy(dst, src, sz);
        __asm__ volatile("" : : "r"(dst), "r"(src) : "memory");
    }
    uint64_t t1 = now_ns();
    free(src);
    free(dst);
    double secs = (double)(t1 - t0) / 1e9;
    return ((double)sz * reps / (1024.0 * 1024.0)) / secs;
}

/* 7. 120Hz Timer Pacing under 4-thread CPU Load */
struct load_ctx {
    _Atomic bool stop;
};
static void *cpu_burner(void *arg) {
    struct load_ctx *l = arg;
    volatile double x = 1.0001;
    while (!atomic_load_explicit(&l->stop, memory_order_relaxed)) {
        for (int i = 0; i < 50000; i++) x = x * 1.0000001 + 0.0000003;
    }
    return NULL;
}
struct timer_res {
    double p50_us, p95_us, p99_us, max_us;
    int drops_1ms;
};
static struct timer_res bench_timer_120hz(void) {
    struct timer_res res = {0};
    struct load_ctx l = { .stop = false };
    pthread_t burners[4];
    for (int i = 0; i < 4; i++) pthread_create(&burners[i], NULL, cpu_burner, &l);
    usleep(50000);

    const int frames = 240;
    const uint64_t period_ns = 8333333ULL;
    double *jit = calloc(frames, sizeof(double));

    struct timespec target;
    clock_gettime(CLOCK_MONOTONIC, &target);
    for (int i = 0; i < frames; i++) {
        uint64_t t_ns = (uint64_t)target.tv_sec * 1000000000ULL + (uint64_t)target.tv_nsec + period_ns;
        target.tv_sec = (time_t)(t_ns / 1000000000ULL);
        target.tv_nsec = (long)(t_ns % 1000000000ULL);
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &target, NULL);
        uint64_t woke = now_ns();
        double late_us = (woke > t_ns) ? (double)(woke - t_ns) / 1000.0 : 0.0;
        jit[i] = late_us;
        if (late_us > 1000.0) res.drops_1ms++;
    }

    atomic_store_explicit(&l.stop, true, memory_order_relaxed);
    for (int i = 0; i < 4; i++) pthread_join(burners[i], NULL);

    qsort(jit, frames, sizeof(double), cmp_double);
    res.p50_us = pct(jit, frames, 50.0);
    res.p95_us = pct(jit, frames, 95.0);
    res.p99_us = pct(jit, frames, 99.0);
    res.max_us = jit[frames - 1];
    free(jit);
    return res;
}

/* 8. O_DIRECT Storage Benchmarks */
struct io_worker_ctx {
    int fd;
    uint64_t max_blocks;
    int ops;
    uint64_t seed;
    bool is_write;
    int done;
};
static inline uint64_t xorshift64(uint64_t *s) {
    uint64_t x = *s;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    return (*s = x);
}
static void *io_rand4k_worker(void *arg) {
    struct io_worker_ctx *c = arg;
    void *buf = NULL;
    if (posix_memalign(&buf, 4096, 4096) != 0) return NULL;
    memset(buf, 0x3c, 4096);
    uint64_t s = c->seed;
    int ok = 0;
    for (int i = 0; i < c->ops; i++) {
        off_t off = (off_t)((xorshift64(&s) % c->max_blocks) * 4096ULL);
        ssize_t n = c->is_write ? pwrite(c->fd, buf, 4096, off)
                                : pread(c->fd, buf, 4096, off);
        if (n == 4096) ok++;
    }
    c->done = ok;
    free(buf);
    return NULL;
}

struct storage_res {
    bool used_odirect, sync_ok, complete;
    size_t written_bytes, read_bytes;
    double seq_write_mbs;
    double seq_read_mbs;
    double rand4k_read_1t_iops;
    double rand4k_read_8t_iops;
    double rand4k_write_qd1_iops;
    double rand4k_write_8t_iops;
};

static struct storage_res bench_storage(const char *dir) {
    struct storage_res res = {0};
    char fpath[512];
    int length = snprintf(fpath, sizeof(fpath), "%s/cross_os_bench_%d.bin", dir, (int)getpid());
    if (length < 0 || (size_t)length >= sizeof(fpath)) return res;

    const size_t chunk = 1024 * 1024; /* 1 MB */
    const size_t total_mb = 512;
    const size_t total_bytes = total_mb * chunk;
    const uint64_t max_blocks = total_bytes / 4096ULL;

    void *buf = NULL;
    if (posix_memalign(&buf, 4096, chunk) != 0) return res;
    /* Incompressible PRNG payload so Btrfs zstd / UFS compression cannot cheat */
    uint64_t rng = 0xdeadbeefcafebabeULL ^ (uint64_t)getpid();
    uint64_t *buf64 = (uint64_t *)buf;
    for (size_t i = 0; i < chunk / 8; i++) buf64[i] = xorshift64(&rng);

    int flags = O_CREAT | O_EXCL | O_RDWR | O_DIRECT;
    int fd = open(fpath, flags, 0600);
    if (fd < 0) {
        flags = O_CREAT | O_EXCL | O_RDWR;
        fd = open(fpath, flags, 0600);
        res.used_odirect = false;
    } else {
        res.used_odirect = true;
    }
    if (fd < 0) {
        free(buf);
        return res;
    }
#ifdef FS_NOCOW_FL
    /* On Btrfs with compress=zstd, FS_NOCOW_FL ensures true raw O_DIRECT I/O without buffered fallback */
    int attr = 0;
    if (ioctl(fd, FS_IOC_GETFLAGS, &attr) == 0) {
        attr |= FS_NOCOW_FL;
        (void)ioctl(fd, FS_IOC_SETFLAGS, &attr);
    }
#endif

    /* Sequential Write 512MB (each 1MB chunk mutated with PRNG so no cross-chunk dedup) */
    uint64_t t0 = now_ns();
    for (size_t i = 0; i < total_mb; i++) {
        buf64[0] = xorshift64(&rng);
        buf64[chunk / 8 - 1] = xorshift64(&rng);
        ssize_t n = write(fd, buf, chunk);
        if (n > 0) res.written_bytes += (size_t)n;
        if (n != (ssize_t)chunk) goto invalid;
    }
    res.sync_ok = fdatasync(fd) == 0;
    if (!res.sync_ok) goto invalid;
    uint64_t t1 = now_ns();
    res.seq_write_mbs = (double)total_mb / ((double)(t1 - t0) / 1e9);

    /* Evict any residual page cache before raw O_DIRECT reads */
    posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);

    /* Sequential Read 512MB */
    if (lseek(fd, 0, SEEK_SET) != 0) goto invalid;
    t0 = now_ns();
    for (size_t i = 0; i < total_mb; i++) {
        ssize_t n = read(fd, buf, chunk);
        if (n > 0) res.read_bytes += (size_t)n;
        if (n != (ssize_t)chunk) goto invalid;
    }
    t1 = now_ns();
    res.seq_read_mbs = (double)total_mb / ((double)(t1 - t0) / 1e9);

    /* 4K Random Read 1T */
    struct io_worker_ctx w1 = { .fd = fd, .max_blocks = max_blocks, .ops = 8000, .seed = 0x123456789ULL, .is_write = false };
    t0 = now_ns();
    io_rand4k_worker(&w1);
    t1 = now_ns();
    if (w1.done != w1.ops) goto invalid;
    res.rand4k_read_1t_iops = (double)w1.done / ((double)(t1 - t0) / 1e9);

    /* 4K Random Read 8T */
    pthread_t th[8];
    struct io_worker_ctx w8[8];
    t0 = now_ns();
    for (int i = 0; i < 8; i++) {
        w8[i] = (struct io_worker_ctx){ .fd = fd, .max_blocks = max_blocks, .ops = 10000, .seed = 0x9e3779b97f4a7c15ULL * (i + 1), .is_write = false };
        if (pthread_create(&th[i], NULL, io_rand4k_worker, &w8[i]) != 0) {
            for (int j = 0; j < i; j++) pthread_join(th[j], NULL);
            goto invalid;
        }
    }
    int tot = 0;
    for (int i = 0; i < 8; i++) { pthread_join(th[i], NULL); tot += w8[i].done; }
    t1 = now_ns();
    if (tot != 8 * w8[0].ops) goto invalid;
    res.rand4k_read_8t_iops = (double)tot / ((double)(t1 - t0) / 1e9);

    close(fd);

    /* Reopen with O_DSYNC for durable 4K random writes */
    int wflags = O_RDWR | O_DSYNC | (res.used_odirect ? O_DIRECT : 0);
    fd = open(fpath, wflags);
    if (fd < 0) goto invalid;
    {
        struct io_worker_ctx ww1 = { .fd = fd, .max_blocks = max_blocks, .ops = 2000, .seed = 0xabcdef12345ULL, .is_write = true };
        t0 = now_ns();
        io_rand4k_worker(&ww1);
        t1 = now_ns();
        if (ww1.done != ww1.ops) goto invalid;
        res.rand4k_write_qd1_iops = (double)ww1.done / ((double)(t1 - t0) / 1e9);

        t0 = now_ns();
        for (int i = 0; i < 8; i++) {
            w8[i] = (struct io_worker_ctx){ .fd = fd, .max_blocks = max_blocks, .ops = 1000, .seed = 0x517cc1b727220a95ULL * (i + 1), .is_write = true };
            if (pthread_create(&th[i], NULL, io_rand4k_worker, &w8[i]) != 0) {
                for (int j = 0; j < i; j++) pthread_join(th[j], NULL);
                goto invalid;
            }
        }
        tot = 0;
        for (int i = 0; i < 8; i++) { pthread_join(th[i], NULL); tot += w8[i].done; }
        t1 = now_ns();
        if (tot != 8 * w8[0].ops) goto invalid;
        res.rand4k_write_8t_iops = (double)tot / ((double)(t1 - t0) / 1e9);
        close(fd);
    }

    res.complete = true;
    goto cleanup;
invalid:
    if (fd >= 0) close(fd);
    res.seq_read_mbs = res.seq_write_mbs = 0;
cleanup:
    unlink(fpath);
    free(buf);
    return res;
}

struct run_metrics {
    double getpid_ns;
    double pf_default_ns;
    double pf_nohuge_ns;
    double pipe_ipc_us;
    double futex_us;
    double fork_exit_us;
    double memcpy_mbs;
    struct timer_res timer;
    struct storage_res io;
    double temp_start_c;
    double temp_end_c;
};

static void print_stat_field(FILE *out, const char *name, double *vals, int n, bool comma) {
    double tmp[32];
    for (int i = 0; i < n; i++) tmp[i] = vals[i];
    qsort(tmp, n, sizeof(double), cmp_double);
    double med = pct(tmp, n, 50.0);
    double sum = 0.0;
    for (int i = 0; i < n; i++) sum += tmp[i];
    double mean = sum / n;
    fprintf(out, "    \"%s\": {\"min\": %.2f, \"median\": %.2f, \"max\": %.2f, \"mean\": %.2f}%s\n",
            name, tmp[0], med, tmp[n - 1], mean, comma ? "," : "");
}

int main(int argc, char **argv) {
    const char *label = "unnamed";
    const char *io_dir = "/var/tmp";
    const char *out_path = NULL;
    int runs = 3;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--label") && i + 1 < argc) label = argv[++i];
        else if (!strcmp(argv[i], "--dir") && i + 1 < argc) io_dir = argv[++i];
        else if (!strcmp(argv[i], "--runs") && i + 1 < argc) runs = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--out") && i + 1 < argc) out_path = argv[++i];
    }
    if (runs < 1) runs = 1;
    if (runs > 16) runs = 16;

    struct utsname uts;
    uname(&uts);
    char gov0[64], gov7[64], bat_cap[32], bat_stat[32];
    read_first_line("/sys/devices/system/cpu/cpufreq/policy0/scaling_governor", gov0, sizeof(gov0));
    read_first_line("/sys/devices/system/cpu/cpufreq/policy7/scaling_governor", gov7, sizeof(gov7));
    read_first_line("/sys/class/power_supply/battery/capacity", bat_cap, sizeof(bat_cap));
    read_first_line("/sys/class/power_supply/battery/status", bat_stat, sizeof(bat_stat));

    struct run_metrics rm[16];
    for (int r = 0; r < runs; r++) {
        if (r > 0) sleep(2);
        rm[r].temp_start_c = read_max_cpu_temp_c();
        rm[r].getpid_ns    = bench_getpid_ns();
        rm[r].pf_default_ns = bench_page_fault_ns(false);
        rm[r].pf_nohuge_ns  = bench_page_fault_ns(true);
        rm[r].pipe_ipc_us  = bench_pipe_ipc_us();
        rm[r].futex_us     = bench_futex_us();
        rm[r].fork_exit_us = bench_fork_exit_us();
        rm[r].memcpy_mbs   = bench_memcpy_mbs();
        rm[r].timer        = bench_timer_120hz();
        rm[r].io           = bench_storage(io_dir);
        if (!rm[r].io.complete) {
            fprintf(stderr, "Rejected storage run %d: written=%zu read=%zu fdatasync_ok=%d\n",
                    r + 1, rm[r].io.written_bytes, rm[r].io.read_bytes, rm[r].io.sync_ok);
            return EXIT_FAILURE;
        }
        rm[r].temp_end_c   = read_max_cpu_temp_c();
        fprintf(stderr,
                "[run %d/%d] getpid=%.1fns pf=%.1fns(noTHP=%.1fns) ipc=%.2fus futex=%.2fus fork=%.1fus memcpy=%.0fMB/s "
                "120Hz_p99=%.1fus(drops=%d) seqR=%.0f seqW=%.0f 4kR1T=%.0f 4kR8T=%.0f 4kW1=%.0f 4kW8=%.0f odirect=%d temp=%.1f->%.1fC\n",
                r + 1, runs, rm[r].getpid_ns, rm[r].pf_default_ns, rm[r].pf_nohuge_ns,
                rm[r].pipe_ipc_us, rm[r].futex_us, rm[r].fork_exit_us, rm[r].memcpy_mbs,
                rm[r].timer.p99_us, rm[r].timer.drops_1ms,
                rm[r].io.seq_read_mbs, rm[r].io.seq_write_mbs,
                rm[r].io.rand4k_read_1t_iops, rm[r].io.rand4k_read_8t_iops,
                rm[r].io.rand4k_write_qd1_iops, rm[r].io.rand4k_write_8t_iops,
                rm[r].io.used_odirect ? 1 : 0, rm[r].temp_start_c, rm[r].temp_end_c);
    }

    FILE *out = out_path ? fopen(out_path, "w") : stdout;
    if (!out) { perror("fopen"); return 1; }

    fprintf(out, "{\n");
    fprintf(out, "  \"label\": \"%s\",\n", label);
    fprintf(out, "  \"uname\": \"%s %s %s %s\",\n", uts.sysname, uts.release, uts.version, uts.machine);
    fprintf(out, "  \"io_dir\": \"%s\",\n", io_dir);
    fprintf(out, "  \"governor_cpu0\": \"%s\",\n", gov0);
    fprintf(out, "  \"governor_cpu7\": \"%s\",\n", gov7);
    fprintf(out, "  \"battery_capacity\": \"%s\",\n", bat_cap);
    fprintf(out, "  \"battery_status\": \"%s\",\n", bat_stat);
    fprintf(out, "  \"runs_count\": %d,\n", runs);
    fprintf(out, "  \"runs\": [\n");
    for (int r = 0; r < runs; r++) {
        fprintf(out,
                "    {\"run\": %d, \"getpid_ns\": %.2f, \"pf_default_ns\": %.2f, \"pf_nohuge_ns\": %.2f, "
                "\"pipe_ipc_us\": %.2f, \"futex_us\": %.2f, \"fork_exit_us\": %.2f, \"memcpy_mbs\": %.2f, "
                "\"timer_120hz_p50_us\": %.2f, \"timer_120hz_p95_us\": %.2f, \"timer_120hz_p99_us\": %.2f, "
                "\"timer_120hz_max_us\": %.2f, \"timer_120hz_drops_1ms\": %d, "
                "\"seq_written_bytes\": %zu, \"seq_read_bytes\": %zu, \"fdatasync_ok\": %s, "
                "\"odirect\": %s, \"seq_read_mbs\": %.2f, \"seq_write_mbs\": %.2f, "
                "\"rand4k_read_1t_iops\": %.1f, \"rand4k_read_8t_iops\": %.1f, "
                "\"rand4k_write_qd1_iops\": %.1f, \"rand4k_write_8t_iops\": %.1f, "
                "\"temp_start_c\": %.1f, \"temp_end_c\": %.1f}%s\n",
                r + 1, rm[r].getpid_ns, rm[r].pf_default_ns, rm[r].pf_nohuge_ns,
                rm[r].pipe_ipc_us, rm[r].futex_us, rm[r].fork_exit_us, rm[r].memcpy_mbs,
                rm[r].timer.p50_us, rm[r].timer.p95_us, rm[r].timer.p99_us,
                rm[r].timer.max_us, rm[r].timer.drops_1ms,
                rm[r].io.written_bytes, rm[r].io.read_bytes, rm[r].io.sync_ok ? "true" : "false",
                rm[r].io.used_odirect ? "true" : "false",
                rm[r].io.seq_read_mbs, rm[r].io.seq_write_mbs,
                rm[r].io.rand4k_read_1t_iops, rm[r].io.rand4k_read_8t_iops,
                rm[r].io.rand4k_write_qd1_iops, rm[r].io.rand4k_write_8t_iops,
                rm[r].temp_start_c, rm[r].temp_end_c,
                (r + 1 < runs) ? "," : "");
    }
    fprintf(out, "  ],\n");
    fprintf(out, "  \"summary\": {\n");
    double v[16];
    #define EMIT(NAME, FIELD, COMMA) do { for (int i=0; i<runs; i++) v[i] = rm[i].FIELD; print_stat_field(out, NAME, v, runs, COMMA); } while(0)
    EMIT("getpid_ns", getpid_ns, true);
    EMIT("pf_default_ns", pf_default_ns, true);
    EMIT("pf_nohuge_ns", pf_nohuge_ns, true);
    EMIT("pipe_ipc_us", pipe_ipc_us, true);
    EMIT("futex_us", futex_us, true);
    EMIT("fork_exit_us", fork_exit_us, true);
    EMIT("memcpy_mbs", memcpy_mbs, true);
    EMIT("timer_120hz_p99_us", timer.p99_us, true);
    EMIT("timer_120hz_max_us", timer.max_us, true);
    EMIT("seq_read_mbs", io.seq_read_mbs, true);
    EMIT("seq_write_mbs", io.seq_write_mbs, true);
    EMIT("rand4k_read_1t_iops", io.rand4k_read_1t_iops, true);
    EMIT("rand4k_read_8t_iops", io.rand4k_read_8t_iops, true);
    EMIT("rand4k_write_qd1_iops", io.rand4k_write_qd1_iops, true);
    EMIT("rand4k_write_8t_iops", io.rand4k_write_8t_iops, false);
    #undef EMIT
    fprintf(out, "  }\n}\n");

    if (out_path) fclose(out);
    return 0;
}
