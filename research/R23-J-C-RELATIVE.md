# R23-J-C relative ppoll candidate — retained negative design evidence

[Candidate](../r23jc/) · [Plan](../r23jc/PLAN.md) · [Final ordinary suite 1](../r23jc/run/verify-1.txt) · [Final ordinary suite 2](../r23jc/run/verify-2.txt) · [Selected absolute refinement](R23-J-C.md)

The first implementation used one absolute CLOCK_MONOTONIC scalar deadline and relative ppoll computed from remaining time. Nonblocking shared flock with capped relative sleep; both verifier/target waits use the same scalar deadline. Direct-child parent-death, path/identity/diagnostics and exact prior-state checks unchanged. It removed J-B's unbounded lock wait and fresh full target budget in ordinary tests. A controlled stop after the last pre-wait sample but before relative ppoll demonstrated a **stale relative timeout**; this was rejected as the selected implementation and refined to an absolute timerfd.

| Frozen baseline | Measured wall ms | Result |
|---|---:|---|
| J-B held under exclusive lock past 10 s | 10,260.275 | Still waiting until release, then success |
| J-B 3 s lock + stalled target | 13,062.579 | Separate 10 s target wait then timeout |

[Baseline raw](../r23jc/run/deadline-baseline.csv). J-C relative candidate 15,222 B, zero shared runtime libraries, 7,942 B unchanged references. Both ordinary final-format suites: each 169 parity + 245 lifecycle + 452 compatibility + 103 deadline assertions (1,938 repeated assertions), 760 seeded cases each (1,520), 12 actual deadline cases each. Initial 169 parity and 90 deadline assertions/11 cases retained, not counted in final totals. [Raw deadlines](../r23jc/run/deadline-2.csv).

| Matched workload | J-B wall / CPU ms rep 1 | Relative wall / CPU ms rep 1 | J-B rep 2 | Relative rep 2 |
|---|---:|---:|---:|---:|
| Healthy | 1.998 / 1.833 | 1.894 / 1.814 | 1.965 / 1.861 | 1.994 / 1.921 |
| 150 ms contention | 152.294 / 2.226 | 154.236 / 2.877 | 152.345 / 2.216 | 154.393 / 2.852 |

60 healthy matched pairs, 24 contended pairs; live coordinator RSS/PSS median 46/46 KiB both (10 pairs), wait4 maxRSS median 28,520 KiB all cells (pre-exec accounting floor). No repeatable healthy speed win, contention increased CPU and wall cost. [Raw benchmark](../r23jc/run/benchmark.csv) · [Live memory](../r23jc/run/live-memory.csv).

## Reproduced gap

A separate literal-byte wait-probe stops the coordinator immediately after computing its relative ppoll timespec and before syscall entry (both children). Verifier resumed promptly; after actual target observed blocked on input, hold parent stopped until 10.25 s from invocation and resume. Relative probe then waited another 10,010.543 ms before timing out, total 20,261.280 ms. Same disposable journal/pointer/pending unchanged, direct child reaped, lock released. Absolute timerfd variant under same fixture: 3.570 ms resume to exit, total 10,258.944 ms, kernel timerfd ticks=1 while stopped, no target FD leak. [Raw race 1](../r23jc-abs/run/race-1.csv) · [Raw race 2](../r23jc-abs/run/race-2.csv). Relative wait-probe is 15,252 B, test-only, independently byte-identical layout/cmp/hex verified. No compiler/assembler. This is a real failure of the relative candidate's admission/operation budget under controlled scheduling, not a speed comparison; retain it and do not ship as preferred. Absolute timer still cannot execute cleanup while parent is stopped, make arbitrary blocking filesystem I/O time-bounded, or undo effects.
