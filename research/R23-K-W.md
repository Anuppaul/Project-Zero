# R23-K-W — procfs-independent native lifecycle stage verification

**Lab verified, isolated lifecycle.** The 22,915-byte static literal-byte x86-64 coordinator derives from frozen KD (16,253 B). Preserve pathname CLI, pinned canonical parser, shared/exclusive lock, absolute timerfd budget, safe pending cleanup and synchronized publication. Exact installed R23-B and R23-C tools are still verified for type, ownership, mode, single link, size, pre-open identity, bytes and EOF, but neither runs nor needs its own executable memfd. A separately embedded pinned 6,605-byte KT verifier is fully sealed, read back, and invoked with the existing held profile directory as FD3, no payload arguments, empty environment, no fchdir or procfs. Child ambient descriptors CLOEXEC, direct-child death guard, pidfd wait and no-new-privileges retained.

| Measurement | Result |
|---|---:|
| Direct frozen/native parity and host consumer assertions | 1,230 |
| Four-way differential/authority/chroot case groups | 860 |
| New milestone case groups/assertions | 2,090 |
| Replayed KA/KB/KC assertions (separate regression) | 5,237 |
| Total KW-suite assertions/groups including replay | 7,327 |
| Prior cumulative retained checks | 8,654 |
| Cumulative checkpoint count (excludes separate replay) | 10,744 |
| Matched fresh launches | 480 |
| KD native size | 16,253 B |
| KW native size | 22,915 B |
| C -O0 size | 43,472 B |
| C -O3 size | 35,272 B |

Retained first replay: KA (664), KB (2,113), KC (2,460) assertions with new production coordinator and generated test-only lifecycle interruption probes, including real process deaths, concurrent readers, absolute lock timeout, canonical state mutations, unsafe pointer/pending types, failed ACK and active-stage corruption. Random stage basenames alter whether sampled state mutations remain canonical, so the second replay reported KB 2,111 assertions (all tests passed). The initial strict CSV-length comparison failed only on this fixture variability; retained [initial log](../r23kw/run/initial-replay-check.txt). Verification now reruns the assertions, checks essential replay evidence and tolerates conditional count variability, requiring exact parity/compare CSVs. Four-way differential against KD and C variants: 320 deterministic state/operation combinations, every truncation of a valid state, 96 sampled bit mutations, every current/previous file mutated through all four commands, extra entries, pending mode and ENOSPC ACK. Exact sealed KT bytes/all six seals and child FD3 inode inspected in separate stopped probes. Actual seccomp denial of fchdir: KW accepts, KD refuses; required FD/read/exec/seal-related syscall denials refuse without pointer/pending changes. Actual fsync and renameat denials leave prior committed pointer and pending candidate, never promote. Actual no-procfs chroot using two real KV-produced signed stages: KW first and replacement activation, status, safe pending recovery, rollback and corruption refusal pass without any loader or shared libraries. KD activation refuses. C variants pass same lifecycle in chroot with only loader/libc (2,220,888 bytes); no libsodium required by lifecycle. Installed signed B/C tools unchanged. [Raw cases](../r23kw/run/) · [Verification](../r23kw/run/verify.txt).

## Matched comparison

Two repeats, 12 rotating groups per workload, five workloads and four implementations. Independent conventional C coordinators use same exact KT seed, old B/C tool checks and native policy, not an all-C replacement of the embedded verifier. Both compiled with GCC -O0/-O3, stripped and dynamically linked. Wall includes process launch, fixture reset and result verification outside timed region. Median wall milliseconds:

| Workload | KD R1/R2 | KW R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|---:|
| First activate | 1.921 / 1.463 | 1.656 / 1.541 | 2.478 / 2.366 | 2.605 / 2.508 |
| Replacement | 3.106 / 3.482 | 3.066 / 3.409 | 3.840 / 3.951 | 4.434 / 4.430 |
| Active status | 1.864 / 1.751 | 1.588 / 1.558 | 2.384 / 2.923 | 2.667 / 2.780 |
| Active recover | 1.601 / 2.075 | 1.705 / 1.453 | 2.523 / 2.952 | 2.648 / 2.385 |
| Rollback | 1.615 / 1.772 | 1.552 / 1.661 | 2.645 / 2.497 | 2.460 / 3.195 |

KW is 35.03% smaller than stripped optimized C excluding external libraries, and 40.99% larger than KD due to extra KT image. KW faster wall medians than both C comparators in all ten cells in this run; mixed against KD. Replacement CPU medians (ms): KD 2.756/2.680, KW 2.983/2.804, C -O0 3.859/3.889, C -O3 4.128/3.542. Wait4 maxRSS includes inherited external harness and is not live runtime-only memory; no memory advantage claim. [Raw timings](../r23kw/run/benchmark.csv) · [Summary](../r23kw/run/bench-summary.txt).

## Boundaries / next

Trusted stable same-UID namespace, quiescent stages, KT second-name-open cannot provide O_PATH atomic reopen; malicious special-file swap can have pre-rejection side effects. No authenticated rollback protection across restored namespace, arbitrary I/O deadline, physical power-cut or production acceptance. Lifecycle alone requires no signature libraries or procfs; upstream signature admission retains inherited libraries, downstream signed launchers still use legacy policy. Existing normal-host J-C consumer tests are not proof of procfs-free consumer execution.

Next proposed R23-K-X: KJ-derived guarded install coordinator using KV and KW; preserve frozen KJ journal protocol, two ACK boundaries, expected-generation checks and explicit recovery, verify actual no-procfs signed installation with separately provisioned signature libraries. Downstream launch migration and signature dependency retirement separate.
