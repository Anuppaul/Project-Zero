# R23-K-D — Consolidated native lifecycle CLI

**Laboratory verified; selected for consolidated footprint, not a speed win.** Frozen parent `c35296dcf9fbb6311964b7ce6f530b6da853077e`. Retain KA/KB/KC independent tools and unchanged R23-G comparator; external authenticated staging remains separate.

## Implementation and footprint

| Artifact | Bytes |
|---|---:|
| KA activate | 15,215 |
| KB status/recover | 15,061 |
| KC rollback | 15,405 |
| Previous three combined | 45,681 |
| KD lifecycle-native | 16,253 |
| Reduction in combined distribution bytes | 29,428 (64.42%) |

One native ELF implements exact four-operation CLI, shared canonical parser (604 unchanged bytes), pinned R23-B/C tool reference bytes (7,942 B once), shared lock/deadline, stage verification, safe scratch handling and publication. Status uses shared lock; other operations exclusive. Empty status/recover return generation zero without creating state. Activate verifies both current and candidate where present; rollback verifies previous independently from corrupt current. Recover fsyncs parent even absent scratch. Both mutations share atomic publisher. No stage removal. Same native CLI constraints as independent tools, fixed lifecycle diagnostic prefix intentionally differs. New binary has one RX LOAD and RW non-executable GNU_STACK, no PT_INTERP or dynamic runtime libraries. Eight 16,283-byte test-only probes retained separately, not included in distribution comparison. Old independent files remain in repo; this is a selected distribution footprint, not repository size reduction.

All new executable instructions are literal machine bytes; Python only external layout, fixtures, tests and benchmarks. Initial layout generation failed due to Python local variable shadowing the metadata-check helper; renamed the loop variable and rebuilt before verification. No failed runtime accepted. SHA-256 and byte-identical rebuild/hex comparison for all nine ELFs. No compiler, assembler, Git CLI or GitHub Actions used.

## Verification

| Suite | Repeat 1 | Repeat 2 |
|---|---:|---:|
| K-A tests with KD activation | 664 | 664 |
| K-B tests with KD status/recover | 2,113 | 2,113 |
| K-C tests with KD rollback and KD activation/status/recover | 2,460 | 2,460 |
| Independent native-v-native parity and consumer | 1,230 | 1,230 |
| Total | 6,467 | 6,467 |

10,474 replay assertions plus 2,460 independent assertions. Fresh frozen parser regression 38,558 differential cases (separate isolated harness), total 51,492 assertions and cases. The replay adapter redirects executable boundaries only: frozen KA activation suite uses temporary executable aliases, KB uses consolidated status/recover plus frozen KA writer probes, KC uses consolidated all four operations. Frozen source assertions unchanged. Tests exercise malformed states, stale generation, previous/current mutation, unsafe scratch and metadata, real contention and lock timeouts, actual SIGKILL on all five activation and rollback publication boundaries and three recovery boundaries. Across two replays, 52 actual KD SIGKILL trials plus 20 frozen KA process-kill trials exercised by KB replay. All passed. Separate paired randomized native-v-native tests use 400 cases per repeat plus actual J-C journal commit/snapshot/check through the consolidated lifecycle, including damaged current and retry protection. Diagnostics are not required identical on refusals; return status/stdout/state/scratch are compared exactly. No claim of operational behavior beyond declared private trusted namespace.

[KA 1](../r23kd/run/ka-1.csv) · [KA 2](../r23kd/run/ka-2.csv) · [KB 1](../r23kd/run/kb-1.csv) · [KB 2](../r23kd/run/kb-2.csv) · [KC 1](../r23kd/run/kc-1.csv) · [KC 2](../r23kd/run/kc-2.csv) · [Parity 1](../r23kd/run/parity-1.csv) · [Parity 2](../r23kd/run/parity-2.csv) · [Parser](../r23kd/run/parser-regression.txt)

## Matched native resource comparison

Two repeats, 30 pairs per case per repeat (360 pairs / 720 launches). Alternating implementation order, setup excluded, exact successful outputs and state checked.

| Scenario | Frozen native wall median ms (1 / 2) | KD wall median ms (1 / 2) |
|---|---:|---:|
| First activation | 1.441 / 1.362 | 1.461 / 1.371 |
| Replacement | 2.499 / 2.572 | 2.586 / 2.571 |
| Empty status | 0.246 / 0.259 | 0.251 / 0.265 |
| Active status | 1.342 / 1.308 | 1.405 / 1.299 |
| Active recover | 1.317 / 1.310 | 1.348 / 1.328 |
| Rollback | 1.346 / 1.354 | 1.343 / 1.382 |

Mixed results; most wall medians slightly slower for KD. No repeatable speed improvement claimed; select on distribution size and parity. CPU and wait4 maxRSS in raw evidence. Held exclusive lock 20 paired live manager observations (40 samples over four operations): both RSS/PSS medians 52/52 KiB. Both wait4 maxRSS medians 28,760 KiB, inherited Python launch high-water; no peak RAM improvement claim. Explicitly not total process tree, model generation time, token efficiency or production throughput.

[Raw timings](../r23kd/run/benchmark.csv) · [Live memory](../r23kd/run/live-memory.csv) · [Summary](../r23kd/run/benchmark-summary.txt)

Environment Debian 13 x86-64, Linux 6.18.64, external Python 3.12.16 and cryptography 50.0.0. Private stable namespace and quiescent pinned stages required. No arbitrary I/O or stdout deadline, hostile same-UID namespace, anti-rollback across namespace restore, actual power cut, Ubuntu physical hardware validation or production acceptance. External Python signed staging is still not native.

## Next
R23-K-E: bounded native signed-stage archive decoding foundation. Start with isolated native gzip/DEFLATE decode of frozen authenticated R23-A archive bytes, strict compressed/expanded caps, checksum/length and malformed representation rejection; compare exact output against frozen external oracle and measure resources. No extraction or publication until independently validated. Keep existing authenticated R23-E admission and R23-F staging unchanged until native staged construction is separately verified.
