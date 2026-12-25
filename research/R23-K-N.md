# R23-K-N · Native generation-guarded quarantine restoration

**Result: lab verified.** Project Zero DBES / SDK lifecycle, Linux x86-64. [ABI](../r23kn/ABI.md) · [Reproduce](../r23kn/) · [Cases](../r23kn/run/cases.csv) · [Benchmark](../r23kn/run/benchmark.csv) · [Verify](../r23kn/run/verify.txt).

The 187,676-byte static ELF is literal x86-64 machine-code layout/relocation and pinned frozen catalog data, independently checking existing KM v2 evidence conditions under one parent lock. No compiler/assembler or shared runtime for native executable. C compiled only as external comparison. KK/KL/KM executables remain unchanged.

## Restoration contract
Explicit EXPECTED_CURRENT generation independent of encoded retained generation; exact retained basename derives original stage name. Refuse all global ambiguity including unrelated retained nonce conflicts, live/unresolved journals, missing stage evidence, invalid bytes, pending/KI residue, future generation and active/previous/receipt reference. Hold root descriptor, verify exact tree, use one no-replace rename and verify same destination identity before parent fsync and acknowledgement. No active pointer mutation, deletion, promotion, implicit retry or rollback. Pair-local inspect reports exact retained or observed stage only. It cannot prove historical acknowledgement or global eligibility.

## Verification
251 new cases: 249 three-way native/C-O0/C-O3 cases (including shared observations of native interruption probes), 2 native-only integration/kernel collision checks. Two additional syscall authority checks: no-replace restoration with other mutation syscalls denied; inspect with even renameat2 and fsync denied. 3,446 prior KM/KL/KK/KJ/KI checks rerun, 3,699 total case/check units (not launches).

Actual KL to KM inventory to KN restoration at five generation combinations including old retained generation and signed-64 maximum. KM records show retained role 6 before, orphan role 4 after, generation unchanged. Every successful restoration preserves exact inode/data/mode/tree and unrelated namespace state; individual corruption and topology cases, active/journal conflicts, parent bound/lock/FD failures, actual KJ install and live/residue checks. SIGSTOP/SIGKILL before rename, after rename, after sync; forced sync error; real no-replace kernel collision and stdout ENOSPC/EPIPE leave evidence available. Mutation rejection and read-only observation match pre-run snapshots excluding atime.

## Measured comparison
360 timed launches (two repeats, 20 matched groups per workload and implementation; rotated order, disposable fixtures reset outside timer). Median wall ms:

| Workload | Native R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|
| One retained | 1.988 / 2.317 | 2.604 / 2.915 | 2.466 / 2.830 |
| Three total stage/retained | 2.146 / 2.484 | 2.706 / 3.165 | 2.855 / 2.916 |
| Twelve plus extra retained | 3.712 / 3.772 | 3.816 / 4.438 | 4.153 / 4.206 |

| Executable | Bytes |
|---|---:|
| Native static | 187,676 |
| Conventional C -O0 dynamic stripped | 203,152 |
| Optimized C -O3 dynamic stripped | 199,056 |

Native is faster in all measured median cells here, not a universal performance guarantee. Raw CPU/wall/RSS retained; wait4 RSS includes inherited pre-exec footprint and is not standalone process memory, so no RSS advantage claim. Dynamic dependencies excluded from C executable size. Same-host warm fixture evidence only.

## Open boundaries
Read-only validation plus explicit rename; no independently authenticated historical ledger or production signing. Restore moves the retained entry (preserves data) and therefore does not itself preserve retained-name history. Trusted stable same-UID namespace required; no hostile concurrent writer guarantee. Process interruption is not physical power-cut testing. No generalized release catalog, physical Ubuntu acceptance, SDK production acceptance or OS completeness claim.
