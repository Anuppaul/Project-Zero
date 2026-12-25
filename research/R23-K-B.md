# R23-K-B — Native staged status and recovery

**Laboratory verified.** Frozen parent: `8656a7c2f8109e74cb26fb8ea7b4954370be69b0`. Frozen semantic baseline R23-G; native verification and admission path reused from R23-K-A. The earlier isolated [parser checkpoint](../r23kb/README.md) is retained.

## Result

| Component | Bytes | Runtime |
|---|---:|---|
| status-recover ELF | 15,061 | static Linux x86-64, no shared libraries |
| Embedded unchanged verifier and launcher references | 7,942 | exact pinned upstream bytes |
| Isolated parser ELF | 959 | unchanged |
| Three test-only checkpoint ELFs | 15,091 each | not production tools |

The new manager accepts exactly `PARENT status|recover`. It opens a trusted caller-owned mode-0700 parent without symlinks, uses bounded shared flock for status and exclusive flock for recover, and verifies the exact canonical committed pointer using the byte-identical parser body from the published state-check ELF (offset 355 through EOF, hash pinned at layout). Absence returns canonical generation zero without creating a pointer. The current stage is independently checked by the sealed pinned R23-B verifier; both pinned tool files and stage namespace are checked via unchanged K-A logic. Previous stage is only validated if subsequently selected by external rollback.

Status performs no explicit namespace writes and ignores pending. Recover checks the active state first and unlinks only the reserved safe owned single-link regular pending file (permission subset 0600, <=512 bytes); never promotes pending. Recover requests parent fsync even when pending is absent, unlike G's absent-pending no-op, to support a retry after interruption between unlink and fsync. It preserves the committed pointer. A failed fsync or acknowledgement can leave cleanup committed; retry is idempotent. No hard arbitrary filesystem-I/O deadline. Status reads may update atime by filesystem policy.

Literal bytes, ELF packing and rel32 layout only. The in-process canonical parser is reused without any byte changes. Test/benchmark and fixture setup use external Python. No compiler, assembler, Git CLI or GitHub Actions used.

## Correctness

| Evidence | Result |
|---|---:|
| Native integrated suite repeat 1 / repeat 2 | 2,117 / 2,113 assertions |
| Frozen K-A regression | 664 assertions |
| Isolated parser regression | 38,558 differential cases |
| Independent native storage/rollback and CLI compatibility | 29 assertions |
| Actual K-A SIGKILL publication checkpoint trials | 20 total |
| Actual recovery SIGKILL cleanup checkpoint trials | 12 total |
| Real writer/read contention rounds | 12 total |
| Real held-lock 10-second timeouts | 2 |

Integrated suites exercise canonical state mutation/truncation, both operations for all 33 stage file mutations, metadata and namespace refusals, symlinks/FIFOs/hardlinks and oversized pending/state, status preservation, safe pending mode acceptance, current vs previous separation, actual writer death, recovery retry, shared/exclusive lock behavior, unchanged J-C consumer, G rollback and failed stdout after cleanup. The independently generated stage names are random, so a few seeded mutations produce another valid name in one run but not the other; the assertion count differs because successful calls have an extra stderr assertion. The independent storage test additionally commits and snapshots records via unchanged J-C after native activation, status, recovery and external rollback.

Initial harness run failed because the test tried to reopen a mode-000 state file as an ordinary UID; no executable result was accepted from that run. The harness correction uses a pre-opened read FD and checks mode/inode/data without changing permissions. Both final runs passed.

[Integration 1](../r23kb/run/integration-1.csv) · [Integration 2](../r23kb/run/integration-2.csv) · [K-A regression](../r23kb/run/ka-regression.csv) · [Parser regression](../r23kb/run/parser-regression.txt) · [Consumer](../r23kb/run/compatibility.txt)

## Resources

Two repeats, 30 matched pairs per scenario per repeat, alternating order, 240 pairs / 480 launches. Stage setup and pending reset outside timing. Fresh-process wall time (ms), CPU separate in raw CSV.

| Scenario | G repeat 1 / 2 | KB repeat 1 / 2 |
|---|---:|---:|
| Empty status | 48.961 / 45.397 | 0.392 / 0.381 |
| Active status (pending ignored) | 50.567 / 47.186 | 1.898 / 1.549 |
| Active recover (pending removed) | 47.271 / 46.511 | 1.725 / 1.531 |
| Empty recover | 45.464 / 45.210 | 0.399 / 0.333 |

Held exclusive lock, ten paired live manager samples: G median RSS/PSS 13,578/10,732 KiB; KB 52/52 KiB. These are manager-only, not total process tree memory. wait4 maxRSS medians were identical (28,512 KiB), reflecting the Python launcher process high-water inheritance; no peak RSS reduction claim from those data. Timing includes interpreter startup, G exclusive lock vs KB shared status lock, and KB's extra empty-recover fsync. Neither these comparisons nor ELF size establish model token/time savings.

[Raw timings](../r23kb/run/benchmark.csv) · [Raw live memory](../r23kb/run/live-memory.csv) · [Summary](../r23kb/run/benchmark-summary.txt)

Environment: Debian 13 x86-64, Linux 6.18.64, external Python 3.12.16, cryptography 50.0.0 for fixture setup. No physical Ubuntu validation, actual power cut, independent hostile same-UID race, production signing/acceptance or stable universal ABI claim. Namespace must remain trusted and stages quiescent. Parent path policy is the narrower native no-symlink walk; diagnostics are intentionally fixed.

## Next

R23-K-C: native rollback of a verified previous stage, expected-generation compare-and-swap, overflow/absent previous refusal, canonical state transition and same atomic publication boundaries as K-A. Test corrupt current recovery via verified previous, stale races, actual SIGKILL, K-A/KB/J-C parity, and resource comparisons. Preserve external G rollback until K-C is separately verified.
