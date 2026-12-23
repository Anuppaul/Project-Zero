# R23-J-C · Native shared monotonic operation deadline

[Selected absolute timerfd implementation](../r23jc-abs/) · [ABI](../r23jc-abs/ABI.md) · [Frozen relative candidate](R23-J-C-RELATIVE.md) · [Final plan](../r23jc-abs/PLAN.md) · [Final suite 1](../r23jc-abs/run/verify-1.txt) · [Final suite 2](../r23jc-abs/run/verify-2.txt)

**Bounded laboratory verification.** Preserve J-B compatibility and J-A direct-child kill/reap and parent-death behavior. One 10-second CLOCK_MONOTONIC budget from early initialization across lock admission, signed-profile verifier and target. Nonblocking shared flock with capped absolute sleeps and checks before/after acquisition; one absolute timerfd (CLOEXEC, zero interval, not rearmed) polled with the direct child pidfd; expiry wins, readiness must be observed before deadline. Child checks same deadline before exec. All new executable instructions literal bytes, external Python layout/rel32, setup and tests only.

| Concern | Frozen J-B | Selected J-C |
|---|---|---|
| Shared lock contention | Blocking flock, no budget | LOCK_NB + capped absolute sleeps/recheck |
| Two child waits | Fresh 10 s each | Same absolute 10 s operation budget |
| Timer readiness after coordinator stopped before poll | No pinned timer | Kernel timer remains readable after resume |
| Lock/verifier timeout | No lock bound; verifier refusal 125 | 125 distinct fixed diagnostics |
| Target timeout | 126 | 126 same target diagnostic |
| Already committed target effects | Not rolled back | Not rolled back |
| Direct-child life and path/security checks | J-A/J-B | Retained |

## Retained failed approach

Before native changes, J-B was observed still blocked under lock after 10.25 s and then completed on release; 3 s lock + actual blocked target elapsed 13.063 s. First relative-ppoll candidate passed ordinary tests but a controlled pre-wait stop reproduced a stale relative timeout. The selected absolute timer fixes that race, not the inability to act while stopped. Both candidates, native bytes, probes, raw timings and reports retained; not an undisclosed failed attempt. [Baseline](../r23jc/run/deadline-baseline.csv) · [Relative report](R23-J-C-RELATIVE.md).

| Controlled pre-wait race | Relative resume → exit ms | Absolute resume → exit ms | Relative total ms | Absolute total ms |
|---|---:|---:|---:|---:|
| Repeat 1 | 10,010.543 | 3.570 | 20,261.280 | 10,258.944 |
| Repeat 2 | 10,048.732 | 1.142 | 20,302.701 | 10,251.677 |

Test-only coordinator stop after final time sample and before wait syscall; resume after ~10.25 s. Actual target blocked reading input. Extra relative wait reproduced twice; absolute timerfd clockid=1, absolute flag, ticks=1 observed while parent stopped, timerfd absent in actual target. Exact 126, fixed stderr, unchanged journal/pointer/pending, direct child reaped, lock released in all four trials. Observer resume-to-exit includes scheduling/reap and external wait, not kernel-delivery latency. [Race 1](../r23jc-abs/run/race-1.csv) · [Race 2](../r23jc-abs/run/race-2.csv).

## Final selected tests

| Evidence | Per suite | Two suites |
|---|---:|---:|
| Byte-identical J-B parity assertions | 169 | 338 |
| Byte-identical J-A/J-B lifecycle assertions | 245 | 490 |
| H/I/J-A/J-B/J-C compatibility assertions | 452 | 904 |
| Deadline assertions | 103 | 206 |
| Actual deadline cases | 12 | 24 |
| Seeded grammar/identity cases | 760 | 1,520 |

1,938 repeated assertions plus 1,520 seeded cases (each exact output/status and untouched state/journal). Two separate paired race experiments (four runs), frozen J-B regression 744 assertions + 760 seeded cases and two baseline deadline cases/15 assertions separately. Relative candidate ordinary suites and initial tests excluded from selected totals. SHA256SUMS, independent re-emission + binary/hex comparison twice, unchanged J-B parity/lifecycle/generation fixtures checked byte-for-byte.

| Selected case | Wall ms repeat 1 | Wall ms repeat 2 | Status | Journal committed? |
|---|---:|---:|---:|---|
| Lock held past budget | 10,034.817 | 10,023.801 | 125 | No |
| Lock released at ~200 ms | 207.482 | 222.541 | 0 | No |
| Generation changed under exclusive lock | 153.651 | 153.756 | 125 | No |
| Blocked target | 10,024.929 | 10,035.294 | 126 | No |
| 3 s lock then blocked target | 10,025.870 | 10,015.549 | 126 | No |
| Healthy commit | 4.839 | 4.220 | 0 | Yes |
| Verifier stopped prearm | 10,010.376 | 10,010.877 | 125 | No |
| Verifier stopped after arm | 10,030.087 | 10,009.498 | 125 | No |
| 3 s lock then stalled verifier | 10,005.121 | 10,006.262 | 125 | No |
| 3 s verifier delay then blocked target | 10,046.147 | 10,043.668 | 126 | No |
| Postseal parent resumed after expiry | 10,250.642 | 10,252.268 | 126 | No |
| Target committed/exited while parent stopped; resumed after expiry | 10,251.324 | 10,251.282 | 126 | Yes |

Last row intentionally demonstrates timeout is not proof of no committed effects. Exact journal, manager pointer (except cooperative stale-generation fixture), pending state, reaping and lock release checked. Actual observer measurements include process startup and scheduling. No shortened deadline. [Raw 1](../r23jc-abs/run/deadline-1.csv) · [Raw 2](../r23jc-abs/run/deadline-2.csv) · [Lifecycle](../r23jc-abs/run/lifecycle-2.csv) · [Compatibility](../r23jc-abs/run/compat-2.csv) · [Seeded](../r23jc-abs/run/generation-2.csv).

## Resources and performance

| Footprint | J-B | Relative candidate | Absolute selected |
|---|---:|---:|---:|
| Production ELF bytes | 14,519 | 15,222 | 15,392 |
| Pinned embedded references | 7,942 | 7,942 | 7,942 |
| Shared runtime library dependencies | 0 | 0 | 0 |
| Test-only postseal probe | 14,549 | 15,252 | 15,422 |
| Test-only lifecycle probe | 14,649 | 15,352 | 15,522 |
| Test-only pre-wait probe | — | 15,252 | 15,422 |

+873 B versus J-B, +170 B versus relative candidate. One extra kernel timerfd closed on child exec; no new shared library. External setup dependencies separately measured in [environment](../r23jc-abs/run/environment.txt). Balanced two repeats of 30 healthy J-B/selected pairs and 12 simulated 150 ms exclusive-lock contention pairs per repeat; 168 total timed launches, setup excluded, including startup and profile verification. External fixture releases lock from a timer thread, actual release times retained.

| Workload / repeat | J-B wall / CPU ms | Selected J-C wall / CPU ms |
|---|---:|---:|
| Healthy 1 | 1.915 / 1.765 | 1.928 / 1.796 |
| Healthy 2 | 1.770 / 1.737 | 1.650 / 1.579 |
| Contended 1 | 153.160 / 2.851 | 154.308 / 3.051 |
| Contended 2 | 152.217 / 2.114 | 153.921 / 2.487 |

No repeatable healthy speed win. Additional contention wall and CPU cost in both repeats (bounded admission tradeoff, not optimization win). wait4 peak RSS medians 28,532 KiB all cells (pre-exec accounting floor, not live native footprint). Ten matched live blocked-target pairs: coordinator RSS/PSS median 48/48 KiB both; target 16/16 KiB J-B and 14/14 KiB selected, pinned target unchanged. [Raw timings](../r23jc-abs/run/benchmark.csv) · [Live memory](../r23jc-abs/run/live-memory.csv).

## Remaining gates and next

This does not guarantee an arbitrary blocking filesystem, fork/close/kill/reap or diagnostic write will return by deadline; the coordinator must be scheduled to act, system suspend excluded by CLOCK_MONOTONIC, and neither deadline nor revocation is atomic with target effects. No injected clock or poll syscall failures, no arbitrary grandchildren, no hostile namespace sandbox, no physical durability/Ubuntu hardware or production signing. R18 physical desktop target and wider GOAL gates remain open.

Next bounded **R23-K-A**: native validated staged activation transaction (activate first, not all manager commands at once), compare to frozen R23-G for exact canonical generation/current/previous, current and candidate integrity verification, exclusive admission, pending-file safety, file fsync/atomic rename/directory fsync, crash/acknowledgement uncertainty and existing consumers. Keep external R23-G rollback/recover/status until native parity is separately verified. Do not claim physical durability from process-kill tests. Final original OS only after production framework release gates.
