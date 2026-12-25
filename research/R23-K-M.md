# R23-K-M · Native quarantine-aware reconciliation and inventory

**Result: lab verified.** Project Zero DBES / SDK lifecycle, Linux x86-64. [ABI](../r23km/ABI.md) · [Reproduction](../r23km/) · [Cases](../r23km/run/cases.csv) · [Benchmark](../r23km/run/benchmark.csv) · [Verification](../r23km/run/verify.txt).

The 186,612-byte static executable is authored by literal machine-byte layout and relocation, with the same independently pinned frozen lab catalog (33 files in 9 directories) as KK. Native runtime has no compiler, assembler, Python, libc, or C dependency. C builds are independent comparisons only. KK v1 remains unchanged; magic PZKM002 defines the extended v2 fixed ABI without changing header/record size. The external decoder reads both versions.

## Behavior
- Recognizes canonical KL generation-bound names including generation zero and signed-64 maximum. Unknown or malformed reserved names are suppressed and flagged.
- Verifies retained bytes, types, modes, owner, single-link regular files and complete topology independently, without executing anything.
- Correlates original stage presence, duplicate source nonce, current/previous pointer, validated receipts, future generation or invalid state. Receipts distinguish missing original versus one/multiple matching quarantine names; stage records distinguish one/multiple retained matches.
- Completes integrity and correlation before orphan role assignment; unsafe or incomplete evidence sets global ambiguity. No-local-conflict role is not historical proof or permission to mutate.
- FD3 authority, nonblocking parent lock, bounded 256 entries, no-follow checks, fixed-length report. No explicit namespace mutation; atime can change.

## Verification
205 new cases (204 matched native/C-O0/C-O3 cases plus one v1 decoder/executable compatibility check), one independent seccomp read-only authority check. Actual native KL at four generations and three SIGSTOP/SIGKILL boundaries, receipt conflicts, future/unknown and malformed state/name, per-file byte/size/mode/missing mutations, directory topology, symlinks/FIFO/hardlinks, entry bound, lock/FD failures. Each matched run compares exact report/exit/stderr and filesystem snapshot, excluding atime. Full KL and prior verification: 3,240 regression checks; total 3,446 including KM. Counts are distinct case/check units, not binary launches.

## Measured comparison
Two repeats of 20 matched groups for each workload and implementation (360 launches). Workloads: empty; two stages and one retained; twelve stages and six retained with additional journal/residue. Fresh processes, rotated run order, exact output comparison. Median wall milliseconds:

| Workload | Native R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|
| Empty | 2.122 / 2.204 | 2.641 / 2.634 | 2.665 / 2.739 |
| Two + one retained | 2.219 / 2.009 | 2.901 / 2.702 | 2.679 / 2.524 |
| Twelve + six retained | 3.758 / 4.280 | 4.312 / 3.917 | 3.749 / 4.277 |

| Executable | Bytes |
|---|---:|
| Native static | 186,612 |
| C -O0 dynamic stripped | 203,136 |
| C -O3 dynamic stripped | 199,040 |

Native wins smaller workloads here; heavy workload varies and optimized C is effectively tied. No universal speed advantage. wait4 RSS includes inherited pre-exec process footprint, so no native memory advantage claimed. Dynamic C dependencies are not included in executable sizes. Raw wall, CPU and RSS rows retained. This is same-host warm-filesystem laboratory evidence, not physical Ubuntu 26.04 acceptance or production hardware.

## Limitations
Exact frozen profile only, not arbitrary signed production packages. Cooperative locks and read-only observations do not establish atomic history against noncooperating same-UID writers. A fabricated retained name and exact bytes cannot prove provenance or past durable acknowledgement. No automatic repair, restoration, activation, deletion or promotion. Physical power-cut, production signing, generalized SDK acceptance and OS gates remain open.
