# R23-K-C — Native validated rollback

**Laboratory verified.** Frozen parent `b5648d26bd5329cc4a8db10a32bc13687f18771b`. R23-G rollback semantic baseline; R23-K-A atomic publication and R23-K-B exact canonical parser are retained unchanged.

## Implementation

| Component | Bytes | Runtime |
|---|---:|---|
| rollback-native ELF | 15,405 | Static Linux x86-64; no shared libraries |
| Embedded pinned verification and launcher reference bytes | 7,942 | Unchanged R23-B/C |
| Embedded canonical parser body and local constants | 604 | Byte-identical published R23-K-B slice |
| Five test-only checkpoint executables | 15,435 each | Not production tools |

CLI `rollback-native PARENT rollback EXPECTED` verifies exact committed pointer metadata and canonical state under an exclusive directory flock, compares expected generation, rejects absent previous or exhaustion, independently opens and validates only previous using the pinned sealed verifier. The current stage is deliberately not opened; damaged or missing current data can be recovered if the pointer and previous remain valid. Refusal leaves the pointer and pending unchanged before publication begins.

The manager selects old previous, increments generation, clears previous (one-step, not toggle), safely removes any owned reserved scratch, creates exclusive scratch, fchmods, writes and fsyncs it, atomically renames it over committed state and fsyncs the parent. No stage directory deletion. Acknowledgement is exact canonical JSON+LF. After rename, a failed response or SIGKILL may leave an already committed rollback; read status and compare generation/current before retry. Existing G remains a frozen comparator/fallback.

All new executable instructions are directly authored literal machine bytes. Python performs external layout, test, benchmark and fixture setup only. No compiler or assembler, Git CLI or GitHub Actions. The executable has one RX LOAD, non-executable RW GNU_STACK and no dynamic interpreter. Hash pin and byte-for-byte reproduction verified for all six new ELFs and matching hex. Two existing local source transfers had one extra trailing newline, removed after matching their frozen Git blob digest; no semantic source change.

## Evidence

| Test | Result |
|---|---:|
| Integrated suite repeat 1 / repeat 2 | 2,460 / 2,460 assertions |
| Frozen K-A regression | 664 assertions |
| Frozen K-B regression | 2,111 assertions |
| Isolated canonical parser regression | 38,558 differential cases |
| Independent unchanged native consumer/CLI compatibility | 30 assertions |
| Actual native rollback SIGKILL publication boundary trials | 20 |
| Native rollback/rollback and rollback/activation contention rounds | 48 |
| Actual reader/recoverer waiting behind stopped rollback rounds | 12 |
| Full real held-lock timeout trials | 2 |

Both integrated suites use G as differential baseline for proper CAS, expected generation boundary, malformed committed state, metadata and safe/unsafe pending paths, previous/current stage content and namespace integrity. Every profile/tool file is mutated in both stages; rollback must reject previous corruption but allow current corruption. Tests use missing and symlink current/previous, all five native publication checkpoints with both healthy and missing current, post-commit failed acknowledgement, retries, read and recover after publication, and application data preservation across generations. With missing current before the rollback rename, KB correctly refuses recovery rather than promoting scratch; KC can still retry using the validated previous stage. Actual SIGKILL and checkpoint evidence is laboratory process-crash evidence, not a physical power-cut result.

[Integration 1](../r23kc/run/integration-1.csv) · [Integration 2](../r23kc/run/integration-2.csv) · [K-A regression](../r23kc/run/ka-regression.csv) · [K-B regression](../r23kc/run/kb-regression.csv) · [Parser](../r23kc/run/parser-regression.txt) · [Consumer](../r23kc/run/compatibility.txt)

## Resources

Two repeats, 30 matched pairs per scenario per repeat, alternating order, pre-staged setup excluded: 180 pairs / 360 timed fresh-process launches. Wall median ms:

| Scenario | G repeat 1 / 2 | KC repeat 1 / 2 |
|---|---:|---:|
| Healthy rollback | 49.620 / 48.138 | 1.664 / 1.604 |
| Pending cleanup | 46.691 / 47.692 | 1.633 / 1.684 |
| Missing current + pending | 46.810 / 47.980 | 1.547 / 1.705 |

CPU medians and sample-by-sample wait4 maxRSS in raw data. Held exclusive lock, ten paired direct manager samples: G median RSS/PSS 13,576/10,728 KiB; KC 52/52 KiB. Manager-only, not full process tree. wait4 maxRSS medians identical (28,616 KiB): no peak memory reduction claim; high-water inherits the launching Python process. Fresh-process wall comparison includes interpreter startup and environment-specific filesystem behavior; no model token/generation-time or causal production throughput claims.

[Raw timings](../r23kc/run/benchmark.csv) · [Live memory](../r23kc/run/live-memory.csv) · [Summary](../r23kc/run/benchmark-summary.txt)

Environment: Debian 13 x86-64, Linux 6.18.64, Python 3.12.16 and cryptography 50.0.0 external fixtures. Stable trusted caller-owned parent and quiescent stages; narrower native path/decimal CLI, fixed diagnostics, 10-second lock+verifier budget, not an arbitrary-I/O or stdout deadline. Canonical pointer is not independently signed or monotonic across whole trusted namespace restore. Actual power cut, physical Ubuntu, hostile same-UID namespace and production acceptance remain unresolved.

## Next
R23-K-D: consolidate native activate/status/recover/rollback into a single lifecycle CLI sharing the canonical parser, verified stage routines, lock policy and atomic publisher. Preserve independent frozen tools; prove parity, failure behavior and compare total executable/runtime footprint before selecting the consolidated candidate. External signed staging remains separate and is not yet a native runtime.
