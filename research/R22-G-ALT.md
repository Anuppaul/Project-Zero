# R22-G-ALT — supplemental client reproducibility and startup/fairness evidence (lab verified)

23 December 2026 · Parent `df49cdf1f84e172e936ad5223af146765d5a1120` ·
[Plan](../r22g-alt/PLAN.md) · [ABI](../r22g-alt/ABI.md) · [Implementation](../r22g-alt/)

## Reconciliation

Independently implemented from R22-F1 before canonical R22-G published at
`50b6e336a3a7134bdb60582b56619359e1b57274`. The canonical result remains
the roadmap baseline; this experiment is supplementary, not a replacement.
Both implementations use the same design. The alternate uses a self-contained
byte-layout helper hard-pinned to the frozen bootstrap hash, slightly different
state-init order and scratch position, and an explicit 8-byte stack alignment
adjustment around the internal clock-adapter call. The canonical clock adapter
already aligns internally before invoking the kernel vDSO; the change is not
evidence of a canonical runtime failure.

## Result

983-byte position-independent direct-machine-byte client engine;
6,355-byte standalone ELF, including exact frozen 4,213-byte R22-D2 bootstrap.
No dynamic loader or user-space shared library. The state machine accepts an
immutable source span, keeps a separate 128-byte context with incremental
FNV digest, sends a strict PZE1 request, shuts down write, receives and checks
all 24 receipt bytes, then requires exact EOF. At most one nonblocking network
syscall and 4096 payload bytes per ready step, clock before/after the syscall;
no-ready calls enforce the original absolute one-second deadline. Up to 16
sessions are visited fairly across each 10 ms poll cycle; terminal descriptors
closed individually. No receiver ABI/code changed.

```mermaid
flowchart LR
 A[Framed local input] --> B[Immutable per-session buffers]
 B --> C[Independent client progress x 1–16]
 C --> D[PZE1 peer]
 D --> E[Validate receipt and EOF]
 E --> F[Ordered result records]
```

Source lengths/bodies and EOF must all be valid before adoption. Local blocking
source/sink outside network deadline. Output records after all network sessions
terminate; receipt is noncryptographic and not evidence of durable storage.
Native instructions authored as literal hex; Python performs byte packing,
rel32 relocation, ELF layout and independent external tests. GCC compiles
comparison executables only. [Byte reproduction and ELF](../r22g-alt/run/verify.txt);
[hashes](../r22g-alt/SHA256SUMS).

## Functional and negative evidence

[Raw tests](../r22g-alt/run/tests.txt).

Each native/dynamic/static build passed 9 boundary and 16 simultaneous 1 MiB
sessions, 4 fragmented receipts, 17 malformed receipts plus 2 healthy peers,
13 healthy mixed sessions with 3 failing peers (wrong receipt, absent receipt
EOF, outbound queue filled before adoption), 6 malformed source inputs with
zero network output, one invalid datagram isolated from a healthy session, and
7 invalid CLI invocations. Independent Python peer checks exact request and
returns oracle receipt. Actual R22-E native servers and selected R22-F1 native
paired receiver each interoperate with four native client sessions, including
empty, short, binary and 1 MiB payloads; verify actual server local output and
client result records.

Direct native component: guarded read-only 1 MiB source, guarded 128-byte state
with canary, null/oversize, no-ready, 256 exact 4 KiB send quanta, receipt
fragmentation and EAGAIN, outbound EAGAIN, invalid offset, terminal
idempotence, exact EOF and independent staggered expiration. No actual
partial successful body send or interrupted syscall forced; partial receipt
reads and EAGAIN forced. Native mixed test observed all 13 healthy child FDs
closed by 74.312 ms while stalled peers remained open until expiry at 1.043057 s
(includes startup and local source reads). Peer response send time for tiny peer
11.081 ms, not its completion time. No hard scheduler fairness guarantee.

## Matched performance

[Raw transactions](../r22g-alt/run/transactions.csv) ·
[Summary](../r22g-alt/run/summary.csv) ·
[Startup](../r22g-alt/run/startup.csv) ·
[Environment and comparator hashes](../r22g-alt/run/environment.txt).

Two repeats, 1/8/16 sessions, 0/64 KiB/1 MiB each, 8 matched four-way groups
per cell: **144 groups, 576 timed batches, 1,632 client launches**. Rotated and
reversed build order, one allowed CPU, warmed independent Python peers and
preallocated socketpairs/source/output files. Timing starts before process
launch and ends after verified peer exchange and client completion (output
records checked after timing); CPU summed wait4 user+system of client children
only. R22-E process-per-session bound comparator consumes individual raw
source inputs and emits individual raw receipts, not common framed local
I/O; all wire payloads and verification equivalent. Dynamic and static C
mux compare the same local framing, algorithm, progress schedule and result
format as native. Aggregate goodput is launch-inclusive, not wire-only.

| Repeat 2 | Native mux | Dynamic C mux | Static C mux | Native processes |
|---|---:|---:|---:|---:|
| 16 empty wall | 0.675 ms | 1.207 ms | 1.009 ms | 4.375 ms |
| 16 × 64 KiB wall | 4.614 ms | 7.638 ms | 6.835 ms | 8.702 ms |
| 16 × 1 MiB wall | 57.452 ms | 92.113 ms | 91.309 ms | 51.561 ms |
| 16 × 1 MiB CPU | 37.753 ms | 71.603 ms | 70.621 ms | 40.797 ms |
| 16 × 1 MiB goodput | 278.496 MiB/s | 173.699 MiB/s | 175.230 MiB/s | 310.313 MiB/s |

Native mux wins all 18 wall and all 18 CPU median cells against each matched
C mux variant. Wall reductions vs dynamic 37.63–71.03%, static 32.49–55.02%.
Process comparison is mixed: native mux wins 10/18 wall and 11/18 CPU cells.
It loses wall on eight and sixteen large streams in both repeats; repeat two
16 large wall is 11.42% slower than processes despite lower CPU. Retain those
losses; hypothesis supported for small/concurrent overhead, not universal.
Next optimize the large-stream client without weakening the bounded contract.

32 separate matched startup groups (128 launches), empty source launch to
first full 16-byte request header: repeat two medians native mux 0.183 ms,
dynamic C 0.774 ms, static C 0.465 ms, native process 0.235 ms. Repeat one
native mux 0.190 ms vs native process 0.189 ms (near tie/slight loss). Includes
source collection, bootstrap/adoption, first header; not pure ELF loader time.

## Footprint

[Raw memory](../r22g-alt/run/memory.csv) ·
[Summary](../r22g-alt/run/memory-summary.csv). 80 batches, five observations per
build/8 or 16 sessions/empty or 1 MiB each; hold all receipts after request EOF,
sample after 20 ms then complete/verify. RSS/PSS summed across child clients;
not peak memory or entire system. Mapped shared files counted once, actual
file bytes (not installed package delta or resident memory).

| | Native mux | Dynamic C mux | Static C mux | Native processes |
|---|---:|---:|---:|---:|
| Executable bytes per process | 6,355 | 18,664 | 676,296 | 5,183 |
| 16 empty RSS/PSS KiB | 32/28 | 568/134 | 604/596 | 452/260 |
| 16 full RSS/PSS KiB | 16,416/16,412 | 16,952/16,518 | 16,988/16,980 | 16,844/16,652 |
| Mapped shared user-space bytes | 0 | 2,220,888 | 0 | 0 |

Linux x86-64 Debian lab, 4 KiB pages; kernel/vDSO dependency remains. CPU
topology unavailable in lab. No AI generation time or model token telemetry
instrumented. No physical Ubuntu or release claim.

## Direct reconciliation comparison

[Raw alternate/canonical matched pairs](../r22g-alt/run/canonical-compare.csv) ·
[Summary](../r22g-alt/run/canonical-summary.csv). After detecting the competing
commit, fetched the actual canonical executable by connector, verified its
SHA256 `3e28bf283b0563a7b32ca3fc17e8612f03ba4c085d8f6fd1150d7768af66385c`
and ran 96 matched pairs / 192 client launches (2 repeats, 16 groups each for
empty first-header startup, 16 × 64 KiB, 16 × 1 MiB), same oracle, pinned CPU
and alternating order. Alternate hash in SHA256SUMS.

| Repeat 2 | Alternate | Canonical |
|---|---:|---:|
| Empty first header | 0.163 ms | 0.166 ms |
| 16 × 64 KiB wall | 4.383 ms | 3.995 ms |
| 16 × 1 MiB wall | 58.305 ms | 62.009 ms |
| 16 × 1 MiB CPU | 38.899 ms | 41.222 ms |

Repeat 1 startup 0.346 vs 0.342 ms; 16 large wall 57.388 vs 57.284 ms.
Alternate wins 1/2 startup, 1/4 batch wall and 3/4 CPU medians. No repeatable
overall alternative win: canonical remains selected. Dedicated startup,
healthy FD closure and homogeneous concurrent small/empty workloads provide
supplementary evidence for R22-G1.

## Next and remaining gates

**Canonical R22-G1 (unchanged):** profile client large-stream source collection versus per-ready
syscall/hash/scheduling; test bounded paired client hashing or other measured
optimization against the frozen canonical R22-G with mixed-size and large 8/16 sessions,
preserving exact digest, absolute deadlines and independent progress.
Do not replace a verified candidate on one-run-only wins. Existing receiver
optimization remains independent. True cross-UID/abstract socket acceptance,
QEMU/storage power-cut, physical Ubuntu, stable SDK integration, threat
model, isolation, accessibility, packaging/signing, AI integration and
production acceptance remain open. OS starts only after framework gates.
