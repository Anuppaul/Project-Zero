# R23-K-A · Native validated staged activation
[Native activation and probes](../r23ka/) · [Frozen design](../r23ka/PLAN.md) · [Contract](../r23ka/ABI.md) · [Final checks](../r23ka/run/verify-2.txt)

**Bounded laboratory verified, not production acceptance.** Frozen R23-G activation was replaced with direct literal machine-byte x86-64 orchestration, reusing R23-J-C's no-symlink openat2, exact checked tool snapshots, sealed child verification, absolute timerfd/parent-death lifecycle, and nonblocking lock admission (exclusive for this writer). Preserve canonical on-disk identity, current/candidate integrity, and external status/recover/rollback. No new C baseline was required: comparison is the exact existing R23-G Python implementation, pre-staged same signed profile.

| Operation | Native result |
|---|---|
| Exclusive admission | Shared ten-second monotonic verification/admission budget; re-read state after acquisition |
| Identity | Exact expected/current/previous state, checked decimal generation increment; zero only for missing state |
| Integrity | Current and candidate checked against embedded verifier and launcher bytes, both snapshotted and sealed, native verifier executed for each |
| Pending residue | Only safe owned one-link regular scratch with permission subset 0600 removed and parent synced |
| Commit | Exclusive pending create, mode 0600, exact write, file fsync, close, renameat, directory fsync |
| Ack | Exact canonical record after lock closed; uncertain if stdout fails after commit |

## Correctness and interruption

Two independent final suites each **664 assertions**, 1,328 total. Includes exact canonical paired commands (first/replacement/third, digit carry at 9/99/999/10^18/MAX-1, exhausted, generation conflicts), seeded bit mutations and every truncation of an existing state, malformed names, unsafe mode/symlink/hardlink/FIFO/directory and pending metadata, current and candidate tool/profile mutation, stage namespace and modes, concurrent writers, unchanged consumer, explicit output failure. Mutations that retain valid grammar are evaluated against frozen decode and current identity, not blindly rejected. Initial 655-assertion pass before nine extra checks retained separately. Two twice-reemitted binary/hex checks for all six executables.

| SIGKILL point | Observed committed pointer | Pending |
|---|---|---|
| Created | Prior (or absent) | Exists |
| Written | Prior (or absent) | Exists |
| File synced | Prior (or absent) | Exists |
| Renamed | Next | Absent |
| Directory synced | Next | Absent |

All five test-only stop boundaries for first and replacement activation, twice: 20 actual SIGKILL trials, no acknowledgement, prior/next exact, external G recovery verified and residue removed. Twenty-four competing two-writer trials across final suites, exactly one winner per trial and canonical acknowledgement. A real unchanged J-C consumer waits behind stopped exclusive writer; external rollback preserved. Separate consumer exercise performs actual native storage commit/snapshot at generations 1 and 2 and exact journal check/snapshot after G rollback to generation 3. Two real held-lock admission timeouts (10.019/10.009 s observer elapsed), no state change. /dev/full stdout acknowledgement fails with status 1 while next pointer is committed; never infer rollback from refusal. No simulated power-loss claim.

[Cases 1](../r23ka/run/cases-1.csv) · [Cases 2](../r23ka/run/cases-2.csv) · [Storage consumer](../r23ka/run/consumer.txt) · [Byte identities](../r23ka/run/byte-identity.txt). Initial fixture incorrectly rejected a canonical change to previous; corrected based on frozen G behavior. Initial benchmark fixture circular-import failure corrected before timing. Both preserved ([first](../r23ka/run/initial-fixture-failure.txt), [second](../r23ka/run/initial-benchmark-fixture-failure.txt)); neither counted as a successful test or measurement.

## Performance and footprint

240 timed launches, two repeats of 30 alternating-order matched pairs for each first/replacement activation, exact successful acknowledgement and pointer for every launch. Setup and pointer reset excluded; startup-to-exit includes native child verification, fsync and acknowledgement; wait4 CPU includes reaped child CPU. Linux lab results only.

| Workload / repeat | G wall / CPU ms | Native wall / CPU ms |
|---|---:|---:|
| First / 1 | 122.058 / 121.752 | 2.956 / 2.679 |
| First / 2 | 132.010 / 131.989 | 3.519 / 3.175 |
| Replacement / 1 | 135.295 / 134.803 | 6.912 / 6.184 |
| Replacement / 2 | 108.497 / 108.215 | 4.535 / 4.132 |

All four median cells favor native; wall improvements approximately 19.6–41.3×, no claim about different hosts. Wait4 maxRSS medians 28,760 KiB all cells (pre-exec fixture accounting floor, not live native memory). Ten matched held-lock live pairs (sample at ~200 ms).

| Footprint | Frozen G | Native KA |
|---|---:|---:|
| Entry point file | 6,105 B Python | 15,215 B static ELF |
| Imported stage Python file | 9,408 B | 0 B |
| Embedded tool references | 0 B | 7,942 B |
| Interpreter executable | 13,363,368 B | 0 B |
| Interpreter stdlib files (subset) | 46,251,612 B | 0 B |
| Other mapped file sizes, held lock | 13,916,824 B | 0 B |
| Live coordinator RSS / PSS median | 13,588 / 10,738 KiB | 52 / 52 KiB |

Other mapped file size is unique on-disk files from a single held-lock map sample, excludes the process executable; inventories overlap, not additive. Native Linux kernel and unchanged staging dependencies remain. Test-only probes each 15,245 B. [Raw timings](../r23ka/run/benchmark.csv) · [Live memory](../r23ka/run/live-memory.csv) · [Mapping inventory](../r23ka/run/mapped-files.csv) · [Environment](../r23ka/run/environment.txt).

## Boundaries and next
Canonical input only, stricter than Python CLI whitespace/plus/underscore and normalized-path behavior; fixed diagnostic text not byte-parity. Trusted stable private namespace and quiescent staged files, not hostile same-UID isolation. Budget begins before admission; no abort after pending cleanup begins, not a hard deadline for blocking filesystem/fork/reap/stdout operations; process must run to take action. Direct-child lifecycle only. No syscall-error fault injection at fsync/rename, filesystem power-cut, stage-data durability, production signing, physical Ubuntu or OS acceptance. No compiler/assembler or language-generated instructions; Python byte layout/relocation and external tests only.

Next **R23-K-B**: native status and recover against frozen G (verify active stage, exact pointer, no writes for status, safe pending cleanup and parent fsync for recover, appropriate shared/exclusive lock; actual crash and concurrent writer/reader tests). Keep external rollback until separately verified. Production and original OS release gates remain open.
