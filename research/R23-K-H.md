# R23-K-H — native private stage creation

**Lab verified** against parent `10fd7788f064df793a6df8e672c752ca58c3bf1a`. [Native/reproduction](../r23kh/) · [ABI](../r23kh/ABI.md) · [Plan](../r23kh/PLAN.md).

## Hypothesis and implementation

A literal-byte native creator can consume the verified signed release authority and create the exact private R23-F-compatible stage without Python runtime orchestration or active-state publication. Select an explicitly authorized FD3 (owned mode-0700 directory, including O_PATH) instead of accepting arbitrary path strings. Stable trusted parent/same-UID namespace required. No symlink/path traversal from archive names.

```
Signed record on FD0 -> sealed KG execution -> exact index + sealed TAR FD
  -> verify ancillary/EOF/seals/size -> read-only TAR map + independent SHA-256 pin
  -> exclusive random stage name under authorized FD3
  -> eight fixed private directories + 31 catalog files + two signed tools
  -> exact modes / owner / lengths / nlink / readback
  -> independently sealed R23-B verify-profile + root identity
  -> basename acknowledgement (no active pointer)
```

KG verifies the frozen signed record and byte pins, and returns same immutable TAR it validated. K-H independently hashes its complete 194,560 B read-only mapped snapshot; compares exact index, mode/owner/link count/seals, consumes fixed offsets and compiled component names rather than untrusted TAR fields. B/C tool bytes match the pinned signed release. For each file exclusive no-follow dirfd-relative open, mode initially 0600, loop writes then exact catalog fchmod, fstat and exact readback. All newly created entries tracked; reverse unlinkat cleanup on ordinary error, no traversal or deletion of untracked namespace. Stage basename dev/ino/mode/owner compared to root FD before output. Random getrandom basename 16 attempts only on EEXIST. Sealed independent verifier executed from bytes in stage cwd with empty environment; require zero exit and empty output/diagnostics. One sticky 20-second monotonic child-wait budget (KG has 10 seconds), direct child pidfd and parent death signal; final deadline gate before basename acknowledgement. No arbitrary hard kernel I/O deadline.

Exit 0 after exact basename + newline; exit 1 ordinary refusal and cleanup, exit 2 cleanup residue with basename diagnostic. SIGPIPE blocked; stdout failure cleans stage. Forced termination may leave private residue, no acknowledgement or active publication; no automatic stale-stage removal. No physical durability protocol (no stage fsync), no production signing or production acceptance. Existing R23-F remains authoritative while broader release gates remain.

## Native bytes and dependencies

| Item | Bytes |
|---|---:|
| Full static stage creator ELF | 46,509 |
| Embedded exact KG | 28,982 |
| Embedded exact B verifier | 4,877 |
| Embedded exact C launcher | 3,065 |
| Reused native SHA-256 | 965 |
| Reused code/artifact bytes | 37,889 |
| Additional coordinator/header/catalog tables/index/constants | 8,620 |
| Installed unique inherited E loader/libc/libsodium files | 2,596,384 |

ELF SHA-256 `3da1a8b268a19fc617f9772aca9569c96c36da6a5c35eeb8ca16d7deac218d45`. Direct literal machine instructions, rel32 and layout only; no compiler/assembler, external runtime interpreter or source executable path reopen. Exact frozen reused code pinned by SHA-256. Parent static but full chain retains existing E dynamic dependencies. Hex, hashes and byte-identical production rebuild verified. Test probes are separate temporary layouts, not production instructions. The first smoke adapter failed because subprocess FD3 was not explicitly retained; fixed adapter (native binary unchanged).

## Verification

| Primary suite | Cases/assertions/trials |
|---|---:|
| Signed stage seed 2308 | 2,452 (12 accepted, 2,440 rejected) |
| Signed stage seed 2309 | 2,452 (12 accepted, 2,440 rejected) |
| Fault and cleanup trials | 87 |
| Existing KD lifecycle, unchanged J-C storage consumer, concurrency | 44 |
| KG integration regression | 2,733 (2,694 native, 39 external) |
| **Total** | **7,768** |

Each signed stage suite checks every bit of the 256-byte envelope (2,048 cases), 350 sampled payload bit mutations, seeded multibyte mutations, truncation and surplus, valid signed records, parent permissions, non-directory FD, caller umask, O_PATH authority, hostile environment, full output failure and exact independent R23-F parity. Full accepted tree matched independent archive and tool bytes, owner/modes, regular-file link count, exact namespace and actual unchanged R23-B verifier. Existing sentinel, candidate-like directory and active pointer fixture unchanged; no active publication. No repeated test rows counted as separate assertions beyond listed case totals.

Fault probes are separate builds: after root, each of eight dirs, after dirs, a one-byte write attempt followed by refusal for each of 33 file entries, each completed file and before verifier; verifier refusal via test-only incorrect argument. Unknown residue test intentionally injects untracked file and checks exit 2, preserved residue and no stdout. Actual production EPIPE and six RLIMIT_NOFILE trials (four refusals, two verified successes); production full-output ENOSPC checked in main suites. Test-only SIGSTOP before verifier then actual SIGKILL gives no acknowledgement/active pointer and leaves private residue (externally removed in disposable fixture); this is negative durability evidence, not automatic crash cleanup. All ordinary cleanups preserve preexisting entries.

Two KH stages activated/replaced/rolled back through unchanged KD, active J-C storage commits/snapshots reproduced exact journal, status/recover verified. Sixteen concurrently started stage processes (eight valid and eight tampered) created exactly eight unique correct stages, no sentinel changes. KG regression reran exact verified integration suite. Independent verify script reran one signed stage suite, fault trials, integration and KG; not double-counted.

[Cases 1](../r23kh/run/cases-1.csv) · [Cases 2](../r23kh/run/cases-2.csv) · [Faults](../r23kh/run/fault.csv) · [Integration](../r23kh/run/integration.csv) · [KG regression](../r23kh/run/kg-regression.csv) · [Rebuild/verify](../r23kh/run/verify.txt).

## Matched process and stage-creation benchmark

Debian 13 x86-64 lab; two repeats × two scenarios × 20 pairs × two implementations = 160 timed launches. Pre-opened source, alternating order, measure fresh child through completion; check exact accepted stage contents independently and remove stage outside timer. Native adapter passes FD3; unchanged R23-F external Python opens trusted parent path and independently consumes all four artifacts, while KH uses KG immutable TAR and fixed signed tool pins. Includes interpreter startup, actual stage creation and independent verification, not a C/native baseline. Same fixed stage semantics, differing internal orchestration and refusal diagnostics.

| Scenario | Native wall medians (ms) | R23-F wall medians (ms) | Native wait4 CPU medians (ms) | R23-F CPU medians (ms) |
|---|---:|---:|---:|---:|
| Healthy | 11.558 / 10.820 | 88.062 / 80.890 | 10.612 / 10.006 | 88.565 / 81.224 |
| Bad signature | 3.318 / 3.096 | 50.381 / 48.637 | 2.648 / 2.534 | 50.375 / 48.615 |

Ten settled blocked-input parent smaps_rollup observations per implementation (150 ms): native RSS/PSS 72/72 KiB vs external 13,760/10,896 KiB. Parent only, excludes active descendants, not peak/worst-case; wait4 maxRSS affected by launch ancestry. No general speed, physical or hardware acceptance claim.

[Raw timing](../r23kh/run/benchmark.csv) · [Summary](../r23kh/run/benchmark-summary.txt) · [Live memory](../r23kh/run/live-memory.csv).

## Next bounded task

R23-K-I: native stage synchronization and crash-residue recovery policy, separately verified before active publication. Establish durable synchronization ordering, proof of stage identity and controlled stale incomplete-stage handling without deleting preexisting/active/unknown entries; actual crash interruption tests and separate physical power-loss gate. Existing R23-F remains authoritative, no production acceptance.
