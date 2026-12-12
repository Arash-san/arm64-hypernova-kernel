#!/usr/bin/env bash
# Universal ARM64 Hypernova Userspace & Sysfs Tuning (run as root)
set -euo pipefail

applied=0 skipped=0 failed=0
w() {
  if [[ ! -e $1 ]]; then
    printf 'Skipped missing %s\n' "$1" >&2
    skipped=$((skipped+1))
  elif printf '%s\n' "$2" > "$1"; then
    printf 'Wrote %s to %s\n' "$2" "$1"
    applied=$((applied+1))
  else
    printf 'Failed to write %s to %s\n' "$2" "$1" >&2
    failed=$((failed+1))
  fi
}

# 1. Full ARM64 hardware huge pages (2MB THP + 64KB CONT_PTE mTHP + shmem)
w /sys/kernel/mm/transparent_hugepage/enabled always
w /sys/kernel/mm/transparent_hugepage/hugepages-2048kB/enabled always
w /sys/kernel/mm/transparent_hugepage/hugepages-64kB/enabled always
w /sys/kernel/mm/transparent_hugepage/shmem_enabled within_size
w /sys/kernel/mm/lru_gen/enabled 7

# 2. 4x faster schedutil CPU frequency ramp (2000us -> 500us) across all clusters
for p in /sys/devices/system/cpu/cpufreq/policy*/schedutil/rate_limit_us; do
  w "$p" 500
done

# 3. Fast UFS / NVMe flash scheduling (no double-queuing)
for q in /sys/block/sd*/queue /sys/block/nvme*/queue; do
  [ -d "$q" ] || continue
  [ "$(cat "$q/rotational" 2>/dev/null || echo 1)" = "0" ] || continue
  w "$q/scheduler" none
  w "$q/read_ahead_kb" 256
  w "$q/iostats" 0
  w "$q/rq_affinity" 2
done

# 4. Panthor / Mali GPU fast-ramp + fast-idle (if present)
for g in /sys/class/devfreq/*gpu*; do
  [ -d "$g" ] || continue
  w "$g/polling_interval" 10
  w "$g/device/power/autosuspend_delay_ms" 15
done

echo "Writes accepted $applied, skipped $skipped, failed $failed"
(( failed == 0 && applied > 0 ))
