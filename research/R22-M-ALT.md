# R22-M-ALT — independent signed snapshot activation evidence

Original frozen parent: a8f47f0897208a1fad54d97743745648a29c5be4 (R22-L). Canonical R22-M landed concurrently at 2994e95bb0e57e5b1e8c837bd9b62aa1a21a4723. This independent implementation was developed and tested from L, then reconciled as supplemental, not a replacement for canonical M. R22-N subsequently landed at 00abcde9ee526da98f3fa1c03b004e180ce333b2; supplemental evidence does not change the canonical sequence. [Plan](../r22m-alt/PLAN.md) · [Usage](../r22m-alt/README.md) · [Verification](../r22m-alt/run/verification.txt).

## Design and byte provenance

The 8,368-byte ELF integrates the frozen 2,754-byte K package loader and 1,326-byte L verifier, and literal new source-loader/manager instructions. Python only lays out bytes, relative displacements and ELF metadata. Unlike canonical M, the independent source loader seals the entire anonymous 6,479-byte record read-only **before** the R22-L verifier call. The authenticated interior payload pointer is held until process exit; it is never reopened by name. The stage is separately pinned with K and compared byte-for-byte to the original signed payload. The full dynamic relocation page is GNU_RELRO (observed R-only in stopped process); executable segment RX and stack non-executable. No compiler or assembler generated these instructions. An initial functional smoke run preceded the full-page RELRO refinement; the final test and all recorded timing runs use the final bytes. Five ELF/hex pairs rebuilt byte-identically and ten frozen parent artifacts passed checksum verification. [Provenance](../r22m-alt/run/provenance.txt).

```text
trusted root FD → O_PATH / identity-checked procfd → private exact record
    → close read FD → mprotect R → signature + SHA-256 verify
    → operation/version policy → exact payload write + fsync
    → pinned stage snapshot + complete byte equality → renameat2 → root fsync
```

## Acceptance

| Actual tests | Count |
|---|---:|
| Operation/state/source version matrix | 18 |
| Header and signature single-bit changes, both release envelopes | 2,304 |
| Every payload byte low-bit change, both releases | 12,670 |
| Length, substitution, unauthorized and re-signed policy negatives | 30 |
| Remaining CLI, root, source modes/types, lock, replacement, kill/recovery and syscall negatives | 69 |
| **Total status and exact active-state checks** | **15,091** |

Each mutation launched the final lifecycle manager, not only the callable verifier. All 2,304 header/signature and 12,670 payload modifications rejected, including the version-bit change to the other approved package (its original signed envelope no longer matches). Independently reproduced the public test vectors with Python cryptography 50.0.0. Tests replace the source inode, alter signature or payload after approval, and unlink the original; all successful updates stage the original approved bytes. Tests change the inode before readable reopen, rename the root, test lock on shared inherited FD, and replace the stage with the other valid version, changed payload, missing entry, symlink, hardlink and bad mode. Nine actual kill checkpoints span install/update/rollback after approval, before rename and after rename, followed by nine retry/replay checks. Three child-only seccomp EPERM injections (openat2, renameat2 and fsync) rejected with old active intact. Foreign UID file/root fixtures skipped due to chown permission; direct socket/device and mount namespace fixtures not attempted. No arbitrary hostile same-UID writer protection after stage revalidation.

## Matched costs

Linux 6.18.64 x86-64, 4 KiB pages, tmpfs. Two repeats, 15 cycles per repeat, randomized order; 90 paired operations, 180 actual launches with exact active content after each launch. K is the frozen unsigned static manager, ALT is this signed manager; comparison measures incremental security functionality, not equal compiler-language performance. [Raw](../r22m-alt/run/transactions.csv) · [Medians](../r22m-alt/run/summary.csv).

| Repeat | Operation | K wall ms | ALT wall ms | K CPU ms | ALT CPU ms |
|---:|---|---:|---:|---:|---:|
| 1 | Install | 0.406 | 1.302 | 0.290 | 1.199 |
| 1 | Update | 0.392 | 1.300 | 0.323 | 1.237 |
| 1 | Rollback | 0.392 | 1.086 | 0.330 | 1.010 |
| 2 | Install | 0.373 | 1.153 | 0.232 | 1.009 |
| 2 | Update | 0.421 | 1.022 | 0.315 | 0.930 |
| 2 | Rollback | 0.417 | 1.092 | 0.312 | 0.968 |

All six wall/CPU median cells slower. Preliminary timing before adding the startup fixture also lost all cells; [initial summary](../r22m-alt/run/preflight-summary.csv) retained, its per-trial rows were overwritten by the final matched run. No head-to-head comparison with canonical M, no alternate performance win claimed.

Separate early-invalid-operation (launch + init + argument rejection, **not** ready-to-use latency) benchmark, 60 matched pairs/120 launches: repeat 1 K/ALT wall 0.193/0.772 ms and CPU 0.097/0.661 ms; repeat 2 wall 0.159/0.706 ms and CPU 0.084/0.631 ms. [Raw](../r22m-alt/run/startup.csv). The wait4 maximum RSS medians were identical at 19,968 KiB for every cell, consistent with inherited launcher high water; do not interpret these as precise native peak resident usage. Instead, ten actual stopped-child smaps_rollup observations at the equivalent stage-written/pre-revalidation checkpoint give the following median instantaneous footprint:

| | K | ALT |
|---|---:|---:|
| Normal executable bytes | 3,894 | 8,368 |
| RSS KiB | 28 | 736 |
| PSS KiB | 28 | 295 |
| Anonymous KiB | 24 | 124 |

[Raw memory](../r22m-alt/run/memory.csv). File mapping comparison uses diagnostic executable (K 3,924 bytes; ALT 8,368 bytes), not the normal K file. [Observed maps](../r22m-alt/run/mappings.csv).

| ALT file | Installed bytes | Mapped ranges bytes |
|---|---:|---:|
| Diagnostic ELF | 8,368 | 12,288 |
| libsodium.so.23.3.0 | 375,496 | 376,832 |
| libc.so.6 | 1,995,216 | 1,994,752 |
| ld-linux-x86-64.so.2 | 225,672 | 225,280 |

The three shared system files total 2,596,384 installed bytes, not bundled (ISC/component notices for libsodium; LGPL for glibc, as recorded in L). File mappings are not resident memory. Test-only key, trusted loader and procfs, raw active package, cooperative private root. No persistent signed provenance, monotonic rollback state, physical Ubuntu/disk/power-loss, model token/generation telemetry or production trust claim.

## Next

Canonical M and N remain unchanged. At reconciliation, the next canonical roadmap task was R22-O persistent version/replay state and recovery; follow the latest verified checkpoint if it has advanced. R22-M-ALT extends end-to-end negative and footprint evidence, not the production release gate.
