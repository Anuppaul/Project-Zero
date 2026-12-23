# R23-G-ALT · Verified staged activation and rollback/recovery

Independent supplemental result frozen and tested against parent [R23-F](https://github.com/Anuppaul/Project-Zero/commit/04e221da2bc3836cee87c5b1262c5a81d34ae469).
Canonical [R23-G](https://github.com/Anuppaul/Project-Zero/commit/19573097bd995fc46c461b9be9584e96c90c8094) reached main before publication; retain it as the supported baseline. The alternate requests stage-data fsync, measures wait4 peak RSS, and allows reverse rollback but lacks canonical expected-generation checking and one-step rollback policy. **Do not use both tools on the same parent; their pointer formats and locks are incompatible.**

[Original frozen plan](../r23g-alt/PLAN.md) · [Contract](../r23g-alt/ABI.md) · [Reproduce](../r23g-alt/).

## Verified laboratory lifecycle

```text
R23-F authenticated private stages (same fixed 1.0.0 release)
  -> exclusive lifecycle lock -> reverify exact 33 files
  -> candidate file + directory fsync -> parent fsync
  -> exclusive pending -> record fsync
  -> atomic rename (commit active + previous together)
  -> parent fsync -> return pair
```

| Component | Footprint | Attribution |
|---|---:|---|
| New lifecycle.py | 8,690 B | External Python orchestration, **no new native instructions** |
| R23-F stage.py | 9,408 B | Unchanged, prerequisite staging |
| R23-B verifier | 4,877 B | Unchanged static native ELF, sealed execution |
| R23-C launcher | 3,065 B | Unchanged native ELF, pinned during verification, not executed during activation |
| R23-E admission + consumer | 8,544 B | Unchanged native ELFs, stage prerequisite |

Both native tool identities rechecked from stage using fixed pins; R23-B is
launched from a sealed memfd, not mutable extracted executable. Exact 31
profile member inventory and two tools, with external owner/type/mode
checks and native hashes. Active and previous are stored in one canonical
bounded regular record; one cooperative lock, same-directory atomic rename,
no stage deletion. Rollback may recover from damaged current instance to valid
previous; reverse rollback to damaged previous denied. Verification is
quiescent-tree observation, not immutable snapshot. Both instances are the
same signed release, not a version upgrade.

## Correctness and process-death evidence

21 fetched parent blob identities checked; fresh R23-F regression passed
623 staging plus 140 packaged assertions. First G suite passed 229 lifecycle
assertions (retained); strengthened final suites passed 238 lifecycle plus 140
packaged integration assertions each, **756 final repeated assertions**,
not distinct. Relocated supplemental folder was re-tested after canonical G appeared: [reconciled suite](../r23g-alt/run/reconciled-verify.txt) passed another 238 + 140 assertions, byte-identical output to the second final suite. Total three full final-format suites 1,134 repeated assertions, including 45 actual kills (27 prior, 18 committed, 18 pending discarded). An extra sealed native local exchange is checked each run.

| Final suite case | Per run |
|---|---:|
| Staged file mutations independently refused | 33 |
| Malformed active state refused | 9 |
| Actual SIGKILL at deterministic stopped-process checkpoints | 15 |
| Pending-blocked status after interrupted commit | 6 |
| Injected checkpoint exceptions | 5 |
| Injected I/O failures (stage sync, partial pending write, pending sync, rename, final sync) | 5 |
| Packaged integration assertions after activation | 140 |

Additional suite assertions cover strict identifiers, missing/extra entries,
symlink/hardlink/FIFO, incorrect metadata, restrictive umask, lock contention,
pending corruption, corrupt active/previous recovery, exact retained state,
and no FD leaks. Invalid committed target alongside pending is intentionally
not auto-repaired; pending is preserved until operator repair. No denied
operation is represented as successful.

| Real kill checkpoint | Initial | Update | Rollback | Recovery |
|---|---|---|---|---|
| Before pending | Inactive | Prior | Prior | No pending |
| Partial pending | Inactive | Prior | Prior | Discard pending |
| Pending synced | Inactive | Prior | Prior | Discard pending |
| After rename | New | New | New | New pair |
| Parent synced | New | New | New | New pair |

30 real kills across two final suites: 18 prior/uncommitted, 12 committed;
12 pending records discarded after validation, all stages retained. Controlled
stopped-child observations with SIGKILL, not power cut. A failure after rename
can return nonzero yet new state is committed; recovery must inspect, never
blindly retry. [First suite](../r23g-alt/run/first-attempt.txt) ·
[Final 1](../r23g-alt/run/verify.txt) · [Final 2](../r23g-alt/run/verify-final.txt) ·
[Parent regression](../r23g-alt/run/parent-regression.txt) · [Parent identities](../r23g-alt/run/parent-blobs.txt).

## Matched fresh-process measurements

60 pairs, two alternating-order repeats of 30; both use equivalent pre-staged
trees, fresh Python processes. Verify-only is the baseline (same native
sealed reverify and lock); initial activation adds file/directory sync and
state commit. Staging and cleanup are outside the timed interval. CPU sum
computed per launch from wait4 user/system, then median; maximum RSS is kernel
wait4 high-water, can incorporate spawn/pre-exec and waited descendants, not
steady resident or mapped memory.

| Repeat | Verify wall ms | Activate wall ms | Verify CPU ms | Activate CPU ms | Verify maxRSS KiB | Activate maxRSS KiB |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 65.884 | 72.932 | 65.464 | 72.393 | 30,068 | 30,068 |
| 2 | 62.146 | 68.962 | 61.154 | 67.184 | 30,400 | 30,400 |

Paired median wall deltas +3.438/+6.320 ms; nearest-rank p95 wall
96.153/213.426 ms and 103.460/184.710 ms (verify/activate).
Activation is slower in both repeat medians; different scope, not a speed
win. This pre-staged benchmark is not comparable to canonical G's stage-plus-activation fresh-process timing. Installed Python executable 13,363,368 B and selected stdlib
46,251,612 B; inherited staging native libraries 2,596,384 B (separate scopes;
not full transitive or mapped dependencies). [Raw 60-row CSV](../r23g-alt/run/benchmark.csv) ·
[Summary](../r23g-alt/run/benchmark.txt) · [Environment](../r23g-alt/run/environment.txt).

## Limits and next

External Python orchestration; no new Project Zero executable bytes. Trusted
single-threaded owner-only parent, cooperative lock and trusted kernel/procfs,
fixed public test release. No hostile same-UID writer guarantees, no signed
active/version state, no production key or version migration, no power-loss
or physical durability, no global installation, no post-verify atomic tree
snapshot. Active reference does not yet route native application launches.
Canonical next R23-H unchanged: active-reference launch integration using pinned sealed launcher
and actual static SDK components; validate active/previous transitions and
corruption at consumption, measure latency and dependencies. Native lifecycle
distribution, real listener, physical Ubuntu and production gates remain open.
