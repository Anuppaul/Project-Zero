# R23-J-B · Native coordinator path and argument compatibility

[ABI](../r23jb/ABI.md) · [Frozen plan](../r23jb/PLAN.md) · [Reproduce](../r23jb/) · [Final 1](../r23jb/run/verify-1.txt) · [Final 2](../r23jb/run/verify-2.txt)

**Bounded lab verified.** Preserve J-A direct-child parent-death/lifecycle and I signed tool references, strict committed state and storage boundaries. Introduce relative parent paths using the same no-symlink openat2 walk; normalize bounded positive ASCII decimal arguments to canonical digits without changing persisted state; provide fixed best-effort stderr refusal categories without echoing user input. All new native instructions literal machine bytes; Python external byte layout, setup and tests only.

| Policy | H external | I / J-A frozen | J-B |
|---|---|---|---|
| Relative parent | Yes, lexical abspath | No | Yes, actual no-symlink walk |
| Generation +, leading zeros, ASCII surrounding whitespace, underscores | Python int | Canonical digits only | Yes, bounded positive ASCII grammar |
| Unicode digit/whitespace or arbitrarily padded text | Python int (its own limits) | No | Refuse (128-byte cap) |
| Storage symlink alias | Resolve | Refuse | Refuse |
| Parent symlink/.. lexical normalization | Can accept | Refuse absolute symlink walk | Refuse actual symlink walk |
| Invalid usage/generation | argparse 2 or refusal 125 | 125 silent | 125 fixed category when writable |
| Target timeout | 126 | 126 | 126 + fixed diagnostic |
| Ordinary target output/status | Passed | Passed | Passed unchanged |
| Direct-child death protection | No | I no; J-A yes | J-A retained |

## Evidence

Before modifying J-B bytes, ran baseline 61-case matrix on H/I/J-A (203 assertions). J-B accepts 20 successful inputs in this matrix versus six on I/J-A and 27 on H; the 14 newly accepted examples agree exactly with H. Seven H successes intentionally refused by J-B (two Unicode digit spellings, Unicode whitespace, 129-byte zero-padding, parent symlink/.. and two storage symlink cases). Also target invalid input status 1 preserved on all. Remaining cases denied with fixed coordinator class; H can return argparse status 2 on CLI refusals, J-B retains native 125. Exact state/journal checks after every execution. Separate fixed diagnostics tests cover usage and closed/full stderr, no flag changes. Pinned target error and post-seal refusal had empty stderr as expected; no arbitrary nonempty target-stderr fixture.

| Tests | Per final run | Two final runs |
|---|---:|---:|
| Adapted I launch parity (one old 01 refusal moved to matrix) | 169 | 338 |
| Unchanged J-A lifecycle assertions | 245 | 490 |
| H/I/JA/JB differential compatibility assertions | 330 | 660 |
| Seeded grammar/identity cases (each exact result and unchanged state/journal) | 760 | 1,520 |
| Seeded accepted / refused cases | 180 / 580 | 360 / 1,160 |

1,488 repeated assertions plus 1,520 oracle cases in final suites; fresh frozen J-A regression 415 assertions and earlier baseline 203 additional; initial passing runs retained separately, not included in final totals. 24 real J-B direct target deaths after coordinator signals; 12 prearm mismatch refusals and 12 armed stopped-child deaths. Observer signal-to-adopted-reap median 1.138 ms across 24 (range 1.116–1.303 ms), not kernel delivery/deadline. Byte identity verified twice with independent layout/cmp/hex, SHA256SUMS; unchanged frozen lifecycle fixture compared byte-for-byte.

[Baseline matrix](../r23jb/run/compat-baseline.csv) · [Final matrix](../r23jb/run/compat-2.csv) · [Seeded cases](../r23jb/run/generation-2.csv) · [Lifecycle](../r23jb/run/lifecycle-2.csv) · [Parent blob hashes](../r23jb/run/parent-blobs.txt).

## Resource evidence

| Footprint | I | J-A | J-B |
|---|---:|---:|---:|
| Production ELF bytes | 13,481 | 13,659 | 14,519 |
| Embedded unchanged pinned references | 7,942 | 7,942 | 7,942 |
| Runtime shared-library dependencies | 0 | 0 | 0 |
| Post-seal test probe bytes | 13,511 | 13,689 | 14,549 |
| Lifecycle test probe bytes | — | 13,789 | 14,649 |

+860 production bytes vs J-A. H orchestration script 3,931 B alone, not self-contained. External dependencies measured separately in [environment](../r23jb/run/environment.txt).

Two repeats each of 20 balanced canonical four-way groups (160 timed launches); each includes startup, native profile verification and healthy storage-check, setup excluded. Separate H/J-B compatible relative/noncanonical spelling: two repeats of 20 matched pairs (80 more timed launches).

| Workload / repeat | H wall / CPU ms | I wall / CPU ms | J-A wall / CPU ms | J-B wall / CPU ms |
|---|---:|---:|---:|---:|
| Canonical 1 | 52.874 / 51.904 | 2.105 / 1.871 | 1.934 / 1.846 | 1.903 / 1.807 |
| Canonical 2 | 51.822 / 50.828 | 1.728 / 1.656 | 1.809 / 1.720 | 1.900 / 1.785 |
| Relative + normalized 1 | 53.102 / 52.082 | — | — | 1.912 / 1.758 |
| Relative + normalized 2 | 51.808 / 50.357 | — | — | 1.984 / 1.854 |

H remains substantially slower in measured common workloads (~26–28× wall median), not identical threat/lifecycle policies. J-B mixed vs J-A; no repeatable incremental speed win. wait4 median maxRSS 28,516 KiB all cells (pre-exec accounting floor, not live native memory). Eight matched blocked-target four-way groups, 32 live process observations:

| Live median KiB | H | I | J-A | J-B |
|---|---:|---:|---:|---:|
| Coordinator RSS | 13,564 | 48 | 48 | 48 |
| Coordinator PSS | 10,540 | 48 | 48 | 48 |
| Target RSS/PSS | 16/16 | 12/12 | 14/14 | 14/14 |

[Raw timings](../r23jb/run/benchmark.csv) · [Raw live memory](../r23jb/run/live-memory.csv).

## Boundaries and next

Fixed diagnostics poll before one short write and block SIGPIPE around emission, avoiding tested broken/full stderr cases. They are not guaranteed delivered or bounded on racing/slow output FDs; no changes to descriptor flags. Child pre-exec refusal silent and target status 125/126 indistinguishable from some downstream refusals. Same trusted stable parent, quiescent stage, cooperative locking, no symlink/magiclink crossing; not a hostile namespace sandbox, no atomic revocation, no rollback of committed effects or descendant guarantee. No physical durability, Ubuntu desktop hardware, production signing or release acceptance.

Next bounded **R23-J-C**: native monotonic total-operation deadline / lock admission, explicitly distinguish lock wait, verifier and target timeout while retaining direct-child kill/reap and prior-state invariants; test contention, stalls and resource impact. Arbitrary blocking filesystem syscalls or diagnostics cannot be assumed fully bounded. Production ABI/integration and physical/security gates remain open; final OS research follows Phase 5 only.
