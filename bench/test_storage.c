/* Offline fault injection, no storage workloads outside the scratch directory. */
#define _GNU_SOURCE
#include <assert.h>
#include <unistd.h>
static int fault;
static ssize_t test_write(int fd, const void *buf, size_t n) {
    if (fault == 1) return -1;
    if (fault == 2) return n/2;
    return n;
}
static int test_sync(int fd) { return fault == 3 ? -1 : 0; }
static ssize_t test_read(int fd, void *buf, size_t n) { return fault == 4 ? 0 : n/2; }
#define main benchmark_main
#define write test_write
#define fdatasync test_sync
#define read test_read
#include "cross_os_bench.c"
#undef main

int main(void) {
    char dir[] = "/tmp/hypernova-test-XXXXXX";
    assert(mkdtemp(dir));
    const size_t chunk = 1024 * 1024;
    for (fault = 1; fault <= 5; fault++) {
        struct storage_res r = bench_storage(dir);
        assert(!r.complete && r.seq_write_mbs == 0 && r.seq_read_mbs == 0);
        assert(r.written_bytes == (fault == 1 ? 0 : fault == 2 ? chunk/2 : 512*chunk));
        assert(r.sync_ok == (fault >= 4));
        assert(r.read_bytes == (fault == 5 ? chunk/2 : 0));
    }
    assert(rmdir(dir) == 0);
    puts("Storage fault checks passed");
    return 0;
}
