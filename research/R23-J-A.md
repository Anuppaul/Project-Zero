# R23-J-A · Native coordinator direct-child death lifecycle

[ABI](../r23ja/ABI.md) · [Frozen plan](../r23ja/PLAN.md) · [Reproduce](../r23ja/) · [Final suite 1](../r23ja/run/verify-1.txt) · [Final suite 2](../r23ja/run/verify-2.txt) · [Raw lifecycle 1](../r23ja/run/lifecycle-1.csv) · [Raw lifecycle 2](../r23ja/run/lifecycle-2.csv)

**Lab verified, bounded J-A sub-milestone.** Frozen H/I could lose the coordinator shared lock on death while an already executed direct child kept running. In the isolated fixture, both H and I targets accepted a subsequent input and committed the next journal after coordinator SIGKILL. J-A retains I's exact generation/path/tool/sealing checks; adds literal native instructions to capture parent PID before fork, arm PR_SET_PDEATHSIG(SIGKILL), and compare getppid before any tool exec. Coordinator resets and unblocks INT/TERM even when inherited ignored/blocked, and no longer skips child cleanup for pidfd close errors. No compiler or assembler; unchanged embedded pinned verifier/launcher references.

| Scenario (controlled disposable fixture) | Frozen H/I | J-A |
|---|---|---|
| Coordinator SIGKILL after target exec, target blocked reading input | Target survived, lock released; orphan accepted next record | Direct target SIGKILL, reaped, exact prior journal |
| Coordinator INT/TERM after target exec | Not retested for H/I | Parent signal exit; direct target killed |
| Parent killed before child arms (test stopped) | No claim | Stopped child retains lock; upon resume detects parent mismatch and exits 125 before exec |
| Parent killed after arm (test stopped) | No claim | Child killed while stopped, lock releases on exit |
| Direct target signaled while parent alive | I maps signal | J-A retains exact 128+signal and reaps |

The test uses a process-local external subreaper, not part of the native runtime. The baseline intentionally completes its isolated orphan journal mutation and reaps it. Phase probes are not shipped as ordinary-use paths.

## Verification

| Evidence | Per final run | Two final runs |
|---|---:|---:|
| Frozen I active-launch parity assertions on J-A | 170 | 340 |
| New lifecycle assertions | 245 | 490 |
| H/I orphan commits after parent death | 6 | 12 |
| J-A real target deaths on coordinator kill/INT/TERM | 12 | 24 |
| Inherited ignored/blocked INT/TERM reset | 4 | 8 |
| Native child signal status/reap trials | 3 | 6 |
| Prearm parent death/refusal after resume | 6 | 12 |
| Armed stopped-child parent death | 6 | 12 |

Fresh I regression: 170 passed. Initial J-A parity and lifecycle test logs retained, then 830 assertions passed across two final suites, 1,000 including fresh I regression; initial 415 not counted in this total. Each lifecycle trial checks exact prior journal (except the intentionally changed baseline), manager pointer and pending state, plus flock status. Tested verifier and launcher pre-/post-arm stops. Real J-A parent signal to adopted child reap observed median 1.151 ms (24 trials; min 1.121, max 2.870 ms), including external fixture scheduling/reaping; not kernel-delivery latency or a deadline. Six stage/target identity and sealed tool tests from I still pass in repeated parity suites. Exact raw status/interval data retained.

## Resource measurements

| Footprint | I | J-A |
|---|---:|---:|
| Production ELF | 13,481 B | 13,659 B |
| Embedded previously verified tool reference bytes | 7,942 B | 7,942 B |
| Runtime shared-library dependencies | 0 | 0 |
| Test-only post-seal probe | 13,511 B | 13,689 B |
| Test-only lifecycle probe | — | 13,789 B |

178 added production bytes including literal code/rel32, same embedded tool bytes; layout re-emits byte-identical ELF and hex artifacts verified by hashes. External Python and native setup dependencies measured separately ([environment](../r23ja/run/environment.txt)).

Two balanced repeats of 30 fresh matched I/J-A healthy storage-check launch pairs, wall and child CPU including process startup, setup excluded.

| Repeat | I wall ms | J-A wall ms | I CPU ms | J-A CPU ms |
|---|---:|---:|---:|---:|
| 1 | 2.150 | 2.076 | 2.093 | 1.986 |
| 2 | 1.981 | 2.048 | 1.895 | 1.829 |

Mixed wall results, no repeatable speed win. Both wait4 maxRSS medians 28,488 KiB in both repeats (pre-exec accounting floor, not live native memory). 10 matched blocked-target pairs: coordinator median RSS/PSS 48/48 KiB both I and J-A; target 12/12 vs 16/16 KiB, unchanged target bytes. [Raw timings](../r23ja/run/benchmark.csv) · [Live memory](../r23ja/run/live-memory.csv).

## Limits and next step

This does **not** atomically fence lock release and revocation. Kernel death-signal delivery is asynchronous; in-flight/committed target effects are not undone, and a parent can die before child arm or after commit/before acknowledgement. A child externally stopped before arm holds inherited lock until resumed or killed; fixture demonstrates this rather than concealing it. No general descendant or process-group revocation, hostile same-UID sandbox, total deadline, credential-changing target guarantee, signed pointer, production signing or physical durability. I and H retained. Next **R23-J-B**: address explicit remaining H versus I/J-A path/argument compatibility and diagnostic/refusal policy, preserve lifecycle checks, test security and measured resource impact. Framework and OS release gates remain incomplete.
