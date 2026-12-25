# R23-K-O · Native unified SDK lifecycle command surface

**Result: lab verified.** Project Zero DBES / SDK lifecycle on Linux x86-64. [ABI](../r23ko/ABI.md) · [Reproduce](../r23ko/) · [Cases](../r23ko/run/cases.csv) · [Benchmark](../r23ko/run/benchmark.csv) · [Verification](../r23ko/run/verify.txt).

The 312,559-byte static direct machine-code ELF integrates 11 explicit commands dispatching five unchanged pinned native executables: KD, KJ, KL, KM and KN. Their total standalone size is 657,477 bytes. The three large images share an exact 173,631-byte suffix, stored once instead of three times (347,262 bytes not duplicated). The bundled executable is 52.46% smaller than the sum of the five standalone files, including dispatch overhead. Only the selected component is reconstructed, sealed and executed in the same PID. Exact component bytes, FD3 authority, no filesystem path-based executable lookup, empty environment and no fallback are enforced. Child arguments, outputs, exit/signal behavior and separate mutation policies remain unchanged.

## Verification

127 new cases: 80 exact or semantically normalized direct-child/native/C-O0/C-O3 cases; 36 three-facade dispatch/authority/failure cases; 11 native stopped probes (one per command) check byte identity to independent frozen component file, complete six-seal mask, memfd CLOEXEC and extra FD closure. For install, same PID /proc/exe shows the exact pinned child after exec and empty environment, before actual signed stdin transfer. Five additional seccomp checks: mutation-denying inventory run, injected memfd, seal, execveat and close-range failures. All failures preserve namespace and refuse fallback. 3,699 prior KN/KM/KL/KK/KJ/KI checks rerun, 3,831 total case/check units.

Real signed initial/replacement installs, stale and invalid signed input, explicit journal recovery, exact deterministic activate/status/quarantine/restore/rollback/state recovery/inventory workflow with independent standalone children, malformed selector/arity/payload, malformed state, unknown residue, regular/missing/wrong-mode/symlink FD3, O_PATH, lock contention, failed acknowledgement and no automatic retry. Child streams are not reencoded. All parity snapshots exclude atime; independent namespaces normalize inode/timestamps and random install identity via verified state/receipts.

## Benchmark

480 matched fresh launches: two repeats × three workloads × 20 groups × four implementations. C O0/O3 are independent **dispatcher** comparisons carrying the same deduplicated pinned native child bytes; they are not C implementations of the full SDK lifecycle. Direct column executes the relevant standalone native child. Median wall ms:

| Workload | Direct child R1/R2 | Native facade R1/R2 | C -O0 facade R1/R2 | C -O3 facade R1/R2 |
|---|---:|---:|---:|---:|
| Empty status | 2.288 / 1.954 | 2.022 / 1.842 | 2.750 / 2.961 | 3.235 / 2.694 |
| Empty inventory | 2.792 / 2.633 | 2.427 / 2.061 | 2.780 / 2.783 | 2.572 / 2.825 |
| Mixed inventory (12 stages + 6 retained) | 4.436 / 4.836 | 5.006 / 4.664 | 5.695 / 5.596 | 5.973 / 5.630 |

| Executable | Bytes |
|---|---:|
| Five standalone binaries combined | 657,477 |
| Unified native static | 312,559 |
| Unified C -O0 dynamic stripped | 325,984 |
| Unified C -O3 dynamic stripped | 325,920 |

Native facade outperforms both C facade median cells in this run. Direct-child comparison varies; wrapper necessarily performs extra reconstruction/seal/exec and wall results include process-launch/scheduling noise. No claim that facade intrinsically speeds up child execution. Raw CPU/wall/RSS evidence retained; wait4 RSS includes pre-exec footprint, so no memory advantage claim. Dynamic C dependencies excluded from file sizes.

## Limits

Lab-only pinned profile; stable trusted namespace and existing child safety assumptions. Memfd seals prevent in-memory mutation, not tampering with the outer distributed binary. Existing child lock/deadline contracts remain, not a whole arbitrary-I/O deadline. No physical power-cut, production signing, generalized release catalog, SDK production acceptance or OS completeness claim.
