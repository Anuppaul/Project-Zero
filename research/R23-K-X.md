# R23-K-X — procfs-independent guarded signed installation

**Lab verified, guarded install and recovery.** 93,048-byte static literal-byte x86-64 ELF uses exact sealed KV and KW instead of frozen KI/KD. The KJ on-disk journal, generation guard, two bounded ACK writes, independent activation verification, explicit recovery classifications, no-replace retirement and sync boundaries are retained. The outer coordinator still uses fchdir to held parent FD so KW can use its original pathname argument "."; no procfs adapter is needed. Signed installed B/C tools remain byte-identical.

| Measurement | Result |
|---|---:|
| Functional/interruption checks | 83 |
| Signed mutation/refusal/recovery cases | 2,368 |
| Four-way parity/authority/chroot groups | 93 |
| New milestone groups/checks | 2,544 |
| Prior cumulative retained checks | 10,744 |
| Cumulative checkpoint count | 13,288 |
| Matched fresh launches | 160 |
| Frozen KJ size | 79,772 B |
| KX native size | 93,048 B |
| C -O0 size | 108,968 B |
| C -O3 size | 104,872 B |

Exact first and replacement install, stale/malformed generation refusal, signed input mutations (all 2,048 envelope bit flips, 300 payload mutations, 20 multi-bit mutations), real SIGKILL at seven guarded install checkpoints for empty and existing active state, independent competing activation, candidate corruption refusal, journal lock, malformed marker/receipt, collision preservation, fsync failure probes, two actual ACK error boundaries, independent normal-host consumer and rollback. Four-way differential acceptance, recovery of every implementation's valid marked residue by every other one, refusal on unsafe journals, exact sealed KV/KW executable bytes and six seals inspected in stopped test-only probes. Actual early syscall denials (including retained fchdir) refuse before mutation, fsync and renameat2 denials preserve recoverable evidence without activation. Actual user-namespace chroot: KX without signature libraries refuses safely and recovers; after provisioning loader/libc/libsodium (2,596,384 B) KX and both C variants perform exact first and replacement installation and invalid replacement recovery, while frozen KJ refuses first installation. Independent KW status in the chroot confirms active state. No procfs mount. [Cases](../r23kx/run/) · [Verification](../r23kx/run/verify.txt).

The stopped-seed harness initially stopped both KW status and activation; restricted test-only checkpoint to first status (production bytes identical). A later CSV-output variable shadowed its path after successful assertions; corrected harness and reran. Targeted KX suite and exact unchanged upstream checksums are rerun; prior KW/KV recursive suite evidence remains at its verified commit, not falsely represented as newly rerun. This avoids repeated unrelated regression chains while retaining tested prerequisites.

## Conventional comparison

Two repeats, ten rotating groups per first/replacement workload, four implementations. Independently implemented C outer coordinator embeds identical KV/KW native seeds; not an all-C inner pipeline. Stripped, dynamically linked C; fixture setup, prior install and independent exact stage verification outside timing. Wall includes fresh process launch/FD handoff.

| Workload | KJ R1/R2 ms | KX R1/R2 ms | C -O0 R1/R2 ms | C -O3 R1/R2 ms |
|---|---:|---:|---:|---:|
| First | 18.016 / 16.916 | 18.191 / 18.174 | 20.183 / 17.752 | 24.764 / 19.455 |
| Replacement | 18.257 / 19.379 | 20.983 / 18.880 | 22.606 / 20.631 | 22.634 / 20.375 |

KX is 11.27% smaller than stripped optimized C excluding libraries, 16.64% larger than KJ. KX wall faster than C -O3 in all four measured cells, mixed against C -O0 and KJ. Wait4 maxRSS includes external preexec harness; no runtime-only memory claim. [Samples](../r23kx/run/benchmark.csv) · [Summary](../r23kx/run/bench-summary.txt).

## Boundaries and changed priority

Trusted stable namespace, KT second-name-open limitation, local marker is not cryptographic authentication, no physical power-cut or production signing claim. Signed admission still needs signature libraries and downstream legacy launchers still require procfs. These remain explicit release gates, not blockers to independent authoring research.

At the user's direction, stop advancing small installer variants as the default. The next main-goal milestone is [R24 native AI authoring and execution workflow](R24-PLAN.md). KX is retained lab evidence; no claim that this brings the entire DBES or OS to production.
