# R23-K-I — native stage synchronization and crash-residue recovery

**Lab verified** against parent `55dfa8dbf65c09785a7fb68dd179cae85b1a5fde`. [Native/reproduction](../r23ki/) · [ABI](../r23ki/ABI.md) · [Plan](../r23ki/PLAN.md).

## Hypothesis and selected recovery policy

A native coordinator can synchronize a verified private stage and transfer it atomically to its final private name, while reliably distinguishing its own interrupted workspace from an unknown directory. The conservative recovery design is **quarantine, not recursive deletion**: preserve the entire identity-marked workspace, including unknown and partially written contents. This avoids inferring ownership of individual files after an interrupted creation. No automatic purge or active publication. Markerless/invalid workspace is refused and preserved for manual inspection. This local ownership marker binds to parent and workspace device/inode, nonce and exact format; it is not cryptographically unforgeable under hostile same UID.

```
Authorized parent FD3 -> exclusive KD-compatible flock -> exclusive .pz-ki-work
  -> marker write + fsync(marker, work, parent)
  -> sealed KH child (signed admission + verified stage)
  -> fsync 33 files -> bottom-up fsync 8 dirs -> fsync root + source
  -> no-replace rename private stage to parent
  -> fsync source work + destination parent
  -> no-replace retire workspace -> parent sync
  -> own marker unlink + work sync -> empty retired dir rmdir + parent sync
  -> exact basename receipt; no active pointer

recover: valid marked work -> no-replace quarantine rename -> parent fsync
         invalid / unknown work -> refuse, preserve
         no work -> clean (does not imply no quarantine/retired residue)
```

FD3 must be caller-authorized and owned mode 0700; open "." via FD3 for actual lock/sync descriptor, no ancestor path walk. One nonblocking exclusive directory flock serializes with KD. Marker is exactly 64 bytes (magic, parent/work dev+ino, nonce, reserved zero); fsync marker and ancestor directory before child execution. Pinned exact KH from sealed memfd; child death signal,parent identity, pidfd+timerfd 30-second shared child-wait budget (KH and KG have their own bounded child waits). Validate zero child status, exact basename and quiet output. Open each expected directory and file no-follow, confirm metadata and sync, trusted quiescent namespace while processing. Before and after rename verify root name identity against open dirfd. No-replace move of stage and work; no overwrites of existing entries. Existing active/current/previous remain untouched.

Create ordinary failure leaves marked workspace for explicit recovery, even invalid signed input; no rollback of top-level stage after transfer. Markerless creation-window residue refused. Successful transfer followed by ack failure leaves verified private stage, not active. Retire workspace name before own marker cleanup so cleanup interruption doesn't block a new transaction. Recovery never automatically deletes quarantined/retired/top-level stage. Actual fsync error branches fail closed; no arbitrary I/O or scheduling deadline or physical power-loss guarantee; filesystem/hardware results remain separate. Full contract in ABI.

## Native provenance and footprint

| Item | Bytes |
|---|---:|
| Full static coordinator ELF | 55,202 |
| Exact previously verified KH embedded | 46,509 |
| Additional coordinator/header/catalog tables/constants | 8,693 |
| Inherited unique E loader/libc/libsodium installed bytes | 2,596,384 |

Production ELF SHA-256 `4b7f1cdb63208fc5f9cafcf90e62d2aaba542819621eb25a5a163d61b982f5be`. Direct literal instruction bytes plus rel32/ELF layout, exact reused KH and fixed catalog tables. Rebuild byte-identical, hex and manifest checked. No compiler/assembler, external interpreter or executable source reopen for production. Existing KH/KG/E dynamic loader/libc/libsodium dependencies retained; parent static. First external ELF pack had an extra field, fixed before executable testing. Initial fault harness imported the wrong test module, corrected by explicit module spec. Neither is a final native runtime failure.

## Verification

| Primary suite | Passed cases/trials/assertions |
|---|---:|
| Transaction/recovery functional | 72 |
| Interruption/no-replace trials | 60 |
| Lifecycle/consumer and explicit fsync error | 32 |
| Signed mutation/refusal/recovery seed 2309 | 2,368 |
| Signed mutation/refusal/recovery seed 2310 | 2,368 |
| KH signed stage regression | 2,452 |
| **Total** | **7,352** |

Functional suite checks exact synchronized stage against unchanged independent R23-B verifier and previous catalog, clean state, invalid authenticated envelope refused/no top-level stage, recovery marker exact dev/ino/nonce, existing active/pending/preexisting stage/sentinel preserved. Malformed marker fields, size, mode, hardlink, symlink, wrong workspace mode, stale inode, unmarked/symlink work, collision, busy locks, invalid args, incorrect parent descriptor and mode, O_PATH authority and actual acknowledgement ENOSPC. Marked unknown content and symlink preserved intact by quarantine, never followed. Output failure retains verified private stage; no rollback.

Two 2,368-case signed mutation suites each flip every bit in the 256-byte signed envelope (2,048 cases), 300 sampled payload mutations and 20 seeded multibyte mutations, comparing independent signed oracle; each refusal followed by explicit identity-marked recovery preserving preexisting sentinel, no top-level stage. KH regression unchanged.

Interruption harness uses separate test-only SIGSTOP checkpoints and actual SIGKILL at every file-sync (33), every directory-sync (8), workspace/marker/sync/rename/retirement boundaries; tests capture exact pre-recovery state, quarantine valid marker or refuse ambiguous work, preserve top-level completed stage where present, no active pointer change. Actual production parent SIGKILL while KH blocked on input, with input still open, direct orphan SIGKILL observed/reaped using external subreaper. Additional separate child-partial test instrumentation redirects a KH test-only one-byte write probe to SIGSTOP, checks actual 1-byte file, kills parent and reaps orphan, then verifies byte-identical incomplete-tree quarantine. Interruption during recovery before/after parent sync preserves quarantine; no-replace stage/retire name collisions deliberately injected, existing foreign entries unmodified. Seven separate test-only fsync(-1) EBADF fault injections exercise refusal before/after rename/retirement/recovery; not actual disk fsync failure simulation. Test-only binaries not distributed as runtime. Independent KD activation/replacement/status/recover/rollback on synchronized stages plus unchanged J-C journal consumer and recovery while active/previous exist verified; journal exact. Primary counts once; independent verify-script rerun not double-counted.

[Functional](../r23ki/run/cases-1.csv) · [Interruption](../r23ki/run/fault.csv) · [Integration](../r23ki/run/integration.csv) · [Mutations 1](../r23ki/run/mutations-1.csv) · [Mutations 2](../r23ki/run/mutations-2.csv) · [KH regression](../r23ki/run/kh-regression.csv) · [Rebuild/verify](../r23ki/run/verify.txt).

## Matched fresh-process benchmark

Debian 13 x86-64 lab. Two repeats × three workloads × 20 pairs × two implementations = 240 timed launches. Preopened input and parent FD, alternating order, stage output/tree and quarantine tree checked outside timer. Independent external Python baseline uses same exact pinned sealed KH, same file/dir synchronization, marker and no-replace rename/quarantine path; subprocess wait rather than native pidfd protocol, reads pinned KH/index from paths, fresh interpreter/import/startup included. Recovery fixture prepared outside timer. Not a comparison with optimized native C implementation.

| Scenario | Native wall medians (ms) | External wall medians (ms) | Native wait4 CPU medians (ms) | External CPU medians (ms) |
|---|---:|---:|---:|---:|
| Healthy synchronized stage | 11.640 / 10.580 | 53.614 / 47.185 | 10.605 / 9.987 | 54.088 / 46.803 |
| Bad signature | 3.354 / 3.177 | 38.900 / 40.907 | 2.799 / 2.656 | 38.888 / 40.819 |
| Quarantine recovery | 1.612 / 1.501 | 36.990 / 35.620 | 1.121 / 1.196 | 36.390 / 35.302 |

Ten settled blocked-input parent smaps_rollup observations per implementation (200 ms): native RSS/PSS 72/72 KiB vs external 11,768/9,068 KiB. Parent only excludes descendants, not peak. wait4 maxRSS affected by process launch ancestry. No generalized speed or physical durability claim. Sync calls and live-crash outcomes only; no real power-loss experiment.

[Raw timing](../r23ki/run/benchmark.csv) · [Summary](../r23ki/run/benchmark-summary.txt) · [Live memory](../r23ki/run/live-memory.csv).

## Next bounded task

R23-K-J: native end-to-end signed synchronized stage installation and guarded activation orchestration using existing KD lifecycle, independent verification and generation CAS. Establish explicit boundary between staged and active acknowledgement, interrupted-install recovery policy, no implicit promotion. Production signing, physical durability and broader release gates remain open.
