CC ?= gcc
CFLAGS ?= -static -O2 -march=armv8.5-a+lse -pthread -Wall -Wextra

all: cross_os_bench

cross_os_bench: cross_os_bench.c
	$(CC) $(CFLAGS) $< -o $@ -lm

.PHONY: all clean test
test: test_storage
	./test_storage

test_storage: test_storage.c cross_os_bench.c
	$(CC) -O2 -pthread -Wall -Werror=format $< -o $@ -lm

clean:
	rm -f cross_os_bench test_storage
