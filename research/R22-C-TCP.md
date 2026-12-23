# R22-C-TCP · Strict versioned native loopback protocol

**Lab verified; authentication and production networking remain open.**
Pinned main parent `5cba07085ee022dbdc829197e383410246fd7f00` (R22-B).
An independent R22-C Unix-stream implementation was published at
`499db9f8ced82927ac0294ee16e7371be53b9f1f` while this experiment was
running. To preserve both, this variant is archived separately as
R22-C-TCP; the original raw benchmark label R22-C refers only to this
TCP variant. The canonical [R22-C](R22-C.md) offers a stronger same-UID/
optional PID credential policy on inherited Unix streams, but its
abstract socket and foreign-UID tests remain unverified. This TCP
experiment is not a matched transport comparison or an authentication
substitute.

R18/R19 lab results and all earlier research are retained. The next
bounded milestone adds wire compatibility enforcement and explicit peer
policy, not a privileged service.

[Pre-edit plan](../r22c-tcp/PLAN.md) · [Wire/ABI contract](../r22c-tcp/ABI.md) ·
[Reproduction](../r22c-tcp/) · [Native layout](../r22c-tcp/layout.py)

## Implementation and byte provenance

Strict eight-byte PZTX version/type/reserved prefix, followed by the
previous length/payload or length/digest fields. Unknown versions,
wrong direction, any reserved bits, malformed spans, extra bytes and
legacy streams fail closed; local stdout remains the 12-byte digest
record. Both sockets require kernel-reported AF_INET, length 16 and
exactly 127.0.0.1; 127.0.0.2 is rejected even though it is a loopback alias.
No auto downgrade. One absolute R22-B network deadline remains.

Both static native files are R22-B literal machine bytes with explicit
new literal header/peer-check bytes and relative fixups. R22-B's
published client/server and layout SHA-256 matched reconstruction.
The new 88-byte peer helper is identical across the two ELFs, and
its direct-call contract was tested independently. ELF is RX with an
explicit non-executable stack; no interpreter or linked runtime.
Python only packs literals, resolves relative displacements, creates
ELF metadata and provides independent test/benchmark/oracle tools.
GCC builds only the conventional C comparison arms.

## Functional and failure results

| Frozen wire/CLI check | Native | Dynamic C | Static C |
|---|---:|---:|---:|
| Valid, fragmented and paired fixtures | 81 | 81 | 81 |
| Bad request and length | 116 | 116 | 116 |
| Bad response including digest | 182 | 182 | 182 |
| Unsupported version values, both sides | 510 | 510 | 510 |
| Invocation, port and oversize input | 27 | 27 | 27 |
| Actual source alias 127.0.0.2 | 1 | 1 | 1 |
| Total | 917 | 917 | 917 |

All 255 unsupported versions rejected in each direction; single-bit
mutations of all request header/length and response header/length/digest
bytes, all truncated prefixes, extra data and legacy frames tested.
Native additionally passes 18 direct peer checks across both native
images (invalid fd, pipe, unconnected socket, AF_UNIX, listener, exact
TCP peer and TCP alias including borrowed-fd behavior), two actual
R22-B cross-pair rejections and four native/C cross-pair successes.
All 2,775 final wire/CLI/direct/interop cases passed (categories overlap
on some mutated versions; these are test observations, not unique inputs).
Initial suite passed too; its wire/deadline CSVs retained. The final
oversize test uses a live listener to additionally prove no connection
before rejecting 4,097 bytes.

| Final native deadline case | Observed process elapsed | Result |
|---|---:|---|
| Server fast fragmented | 0.216 s | Accept |
| Client fast fragmented | 0.208 s | Accept |
| Server slow trickle | 1.017 s | Reject |
| Server split accept + EOF | 1.027 s | Reject |
| Client slow trickle | 1.001 s | Reject |
| Client stalled EOF | 1.006 s | Reject |
| SIGSTOP beyond deadline, then SIGCONT | 1.226 ms after resume | Reject |

33 final deadline cases across native and both C arms. Includes stalled
accept, partial header and missing EOF. Timing is external monotonic
wall time with scheduler tolerance, not hard real-time. No deterministic
EINTR fault injection. [Final wire](../r22c-tcp/run/wire.csv) ·
[Final deadlines](../r22c-tcp/run/deadline.csv) ·
[Initial wire](../r22c-tcp/run/wire-initial.csv) ·
[Initial deadlines](../r22c-tcp/run/deadline-initial.csv).

## Matched performance (Debian 13 x86-64 lab)

Two separate balanced runs, 32 rounds × 4 fixtures × 4 builds each,
1,024 measured exchanges / 2,048 timed child launches with byte-exact
stdout and status checks. One permitted logical CPU for each benchmark.
C dynamic/static both implement the new strict envelope and peer checks
(`-O3 -march=native -s`, static adds `-static`). R22-B lacks these strict
semantics; its timing is a cost reference, not an equivalent baseline.

Repeat end-to-end median (ms, server start to both child exits):

| Fixture | R22-B | R22-C-TCP | Dynamic C | Static C |
|---|---:|---:|---:|---:|
| Empty | 0.730 | 0.758 | 2.771 | 2.204 |
| 64 B | 0.615 | 0.619 | 2.585 | 2.307 |
| Random 4 KiB | 1.065 | 1.165 | 3.261 | 2.352 |
| Text 4 KiB | 1.135 | 1.280 | 3.274 | 2.739 |

Repeat native startup, client exchange and aggregate child CPU medians:

| Fixture | Startup ms | Exchange ms | CPU ms |
|---|---:|---:|---:|
| Empty | 0.159 | 0.465 | 0.284 |
| 64 B | 0.184 | 0.390 | 0.337 |
| Random 4 KiB | 0.203 | 0.443 | 0.365 |
| Text 4 KiB | 0.184 | 0.439 | 0.379 |

R22-C-TCP has lower startup, exchange, end-to-end and child CPU medians
than both equivalent C variants in all eight fixture/run cells for
each metric. Against R22-B, R22-C-TCP wins end-to-end and CPU in 3/4
first-run cells, but loses all four repeat cells for both metrics.
The strict checks therefore have a measured repeat cost, and first-run
wall wins do not establish an improvement over R22-B. No statistical
significance or universal performance claim.
[Raw 1](../r22c-tcp/run/samples.csv) · [Summary 1](../r22c-tcp/run/summary.csv) ·
[Raw 2](../r22c-tcp/repeat/samples.csv) · [Summary 2](../r22c-tcp/repeat/summary.csv).

## Executable/dependency footprint

| Build | Client bytes | Server bytes | Blocked server median RSS / PSS KiB (repeat) | Mapped shared files / file bytes |
|---|---:|---:|---:|---:|
| R22-B | 1,626 | 1,622 | 24 / 24 | 0 / 0 |
| R22-C-TCP | 1,767 | 1,763 | 24 / 24 | 0 / 0 |
| Dynamic C | 14,568 | 14,560 | 552 / 131 | 2 / 2,220,888 |
| Static C | 676,296 | 676,296 | 604 / 596 | 0 / 0 |

Native adds 141 bytes per executable. Native needs Linux kernel socket/
clock interfaces and x86-64, no installed external user-space shared
library. Dynamic C's mapped files are libc and loader; unique actual
file lengths summed, not package installation delta or resident bytes.
Static C includes its linked runtime. Five blocked-server observations
per build per run, not peak RSS or whole-system footprint. No model
token or generation latency telemetry. [Environment](../r22c-tcp/repeat/environment.txt) ·
[Memory](../r22c-tcp/repeat/memory.csv) · [ELF](../r22c-tcp/run/elf.txt) ·
[Hash manifest](../r22c-tcp/SHA256SUMS).

## Boundary and next gate

Strict address policy and versioning are not authentication; local
processes can impersonate either endpoint and FNV is not a cryptographic
integrity mechanism. One malformed caller can consume the one-shot
server. No remote endpoint, authorization, confidentiality, privileged
operations or production claim. The next bounded milestone is R22-D:
integrate the absolute monotonic deadline and exact-span handling into
a versioned reusable SDK context, independently exercise multiple
callers, error paths and guarded buffers. Evaluate authenticated local
identity or transport separately before privileged integration.
QEMU power-cut tests and real Ubuntu desktop gates remain open;
no OS work or production release is claimed.
