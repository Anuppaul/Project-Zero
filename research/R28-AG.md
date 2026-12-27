# R28-AG — native receipt replay and source binding

Bounded cloud candidate. R28-AF v3 establishes semantic feasibility, but does
not link a report to independently supplied row bytes. New separate
`receipt-replay.elf` (5,125 B), SHA-256
`b2f6e44085e575d607d1836f8a8d0ea05685c1bff0d85c155698bf5dfbaea671`,
validates exact v3 receipt input and an explicit fd3 CSV input, recomputes native
summary/profile metrics and returns a canonical 128-byte PZWRPL01 replay record
binding the receipt, source and report digests. No output until bounded EOF and
both checks succeed. No pathname lookup, compiler, assembler, added runtime
dependency or alteration to frozen binaries. Raw source workspace is bounded
at 65,536 bytes within a 72 KiB stack frame.

| Evidence | Groups |
|---|---:|
| Native receipt/CSV replay, source mutation and descriptor behavior | 14 |
| Actual private Xorg independent source capture and receipt comparison | 3 |
| Fresh installed native authoring build/validate/save/duplicate refusal | 6 |
| Total | 23 |

The first group family includes 96 actual native consumer reports, including
empty and 3,120-row boundary inputs, exact independent Python SHA-256
comparison of every proof, per-byte malformed and numeric source mutations,
all representative receipt high-bit mutations and input truncation, wrong row
count and source length. Also actual pipe fragmentation and EOF gating,
connected UNIX stream, named FIFO, nonblocking empty/missing/inaccessible
source and closed output. Aggregate collisions are deliberately tested:
different CSV bytes with the same summary/profile report yield different
source digests. Both actual private Xorg sealed receipt workflows match the
separate strict-v8 captured 63-byte stream; removing a row is refused.

This does not prove that the supplied source was consumed in the original
publisher session, nor authenticate the caller, receipt or replay record.
Private Xorg tests use separate matching sessions, not a physical witness.
Blocking input/output deadlines remain caller responsibility. Existing
R28-AF v3 receipt and earlier frozen releases remain unchanged. R28-AC
external gates remain blocked; no gate promoted; the 23 groups are separate
candidate evidence alongside the 2,993 prior acceptance baseline.

[ABI](../r28ag/ABI.md) · [README](../r28ag/README.md) ·
[Descriptor/replay tests](../r28ag/tests.txt) · [Private Xorg](../r28ag/xorg.txt) ·
[Installed author](../r28ag/author.txt) · [Replay](../r28ag/verify.sh).
