# R23-K-T — procfs-independent FD-native profile verifier

**Lab verified standalone; not yet integrated into lifecycle.** 6,605-byte static byte-authored ELF checks the unchanged R23-A 31 regular files and 7 directory nodes from explicitly authorized FD3. Frozen R23-B (4,877 B, pathname ABI) and KS distribution unchanged. External layout uses literal machine bytes and the exact pinned 965-byte SHA-256 module.

## Evidence

| Measurement | Result |
|---|---:|
| New functional/race/chroot case groups | 483 |
| Syscall authority/denial checks | 7 |
| Retained prior case groups/checks | 4,960 |
| Total case groups/checks | 5,450 |
| Fresh process timed launches | 480 |
| New native executable | 6,605 B |
| Frozen R23-B executable | 4,877 B |
| C -O0 executable | 18,736 B |
| C -O3 executable | 14,640 B |

Exact metadata, all file hashes including profile.json, exact EOF, directory counts, no mount crossing and recheck of directory/name/file identity. Four-way same-fixture comparisons (frozen R23-B, new native, C -O0, C -O3), every file three-position mutations, size/mode/missing/symlink/hardlink/FIFO/directory/same-count replacement, directory integrity, randomized mutations and explicit FD authority. Actual bind mount crossings for a subdirectory and a regular file in private user/mount namespaces all refused. The first mount fixture inadvertently kept a directory FD from outside the new mount namespace (thus selected original tree); corrected test acquires FD inside mounted namespace. Actual minimal user-namespace chroot with only profile and two native executables, no procfs, loader or shared libraries: FD verifier passes, frozen R23-B refuses, FD verifier refuses corrupted profile. Seven separate stopped-process probes test replacement, FIFO/symlink swap, post-read modification, post-file replacement and directory mutation; extra inherited FD closed. Targeted syscall allowlist allows read, openat2, fstat, getdents64, close, fcntl, close_range, exit and initial execve only; exact verified run succeeds without conventional path opens or writes, denial of required syscalls refuses. [Checks](../r23kt/run/cases.csv) · [Verification log](../r23kt/run/verify.txt).

## Matched comparison

Two repeats, 20 rotating groups per workload (healthy, early ABI.md digest failure, late tools/smoke.py failure), four binaries, 480 fresh process launches. Same external FD harness even for frozen B (legacy uses pathname). C is independently implemented equivalent new FD policy, scalar SHA-256, libc directory enumeration, dynamically linked; C is comparison only. Wall includes preexec/FD harness and process startup; CPU and wait4 maxRSS recorded, not live runtime-only memory. Workload fixture unchanged.

| Workload | Frozen R23-B ms R1/R2 | Native FD ms R1/R2 | C -O0 ms R1/R2 | C -O3 ms R1/R2 |
|---|---:|---:|---:|---:|
| Healthy | 2.862 / 2.547 | 2.786 / 2.442 | 5.555 / 6.659 | 3.727 / 2.846 |
| Early reject | 1.742 / 1.556 | 1.522 / 1.370 | 2.271 / 2.150 | 2.246 / 2.147 |
| Late reject | 2.497 / 2.722 | 2.592 / 2.400 | 6.302 / 6.261 | 2.969 / 2.914 |

Healthy CPU median (ms): B 2.106/2.051, FD 2.147/1.999, C -O0 5.075/6.188, C -O3 3.162/2.576. New binary is 54.88% smaller than stripped optimized C (excluding external C libraries); 35.43% larger than frozen B due to FD identity/name and directory rechecks. New native wall median is faster than both C comparators in all six cells in this run; versus B mixed in late-reject. Wait4 RSS includes Python preexec inherited memory and does not demonstrate a native memory advantage. [Raw timings](../r23kt/run/benchmark.csv).

## Boundaries / next

Procfs dependence removed only from new standalone verifier. Linux openat2 with NO_XDEV/NO_MAGICLINKS/NO_SYMLINKS/BENEATH constrains relative names. R23-B reopened held O_PATH identity using procfs; unprivileged procfs-free second name-open cannot provide equivalent atomic reopen. O_PATH preflight plus no-follow/nonblocking/no-ctty read open, identity/metadata comparisons, full hash and post-name/dir checks refuse tested substitutions; malicious special-file swap could still cause side effects on open before comparison. Stable trusted quiescent namespace required, not hostile namespace sandbox or atomic snapshot. No ownership authentication, ACL/xattr policy, physical durability or production signature proof. No payload executed. R23-E loader/libc/libsodium dependency remains.

Next proposed R23-K-U: isolated native private-stage pipeline variant using this FD verifier in place of sealed R23-B, validate in chroot with separately provisioned inherited signature libraries but no procfs; preserve frozen R23-H/KH and signed release/catalog pins. Later integration into full SDK and signature dependency retirement remain separate.
