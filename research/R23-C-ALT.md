# R23-C-ALT — Independent two-reader sealed launch and resource evidence

**Status:** supplemental laboratory experiment verified, not canonical replacement or production acceptance. Independently started from R23-B `d0813ad83648a2d8abfe6afde2c87635f1d447e8`. During local validation canonical R23-C arrived on main at `33f8526824fa00f9881717def5f1654e0888a5a1`. Reconciled under a distinct directory and report; canonical six-target implementation, its security policy and R23-D next milestone remain unchanged. Four upstream binary/catalog blob identities checked against connector-pinned parent; current documentation blobs checked before reconciliation.

[Implementation](../r23c-alt/) · [Frozen plan](../r23c-alt/PLAN.md) · [ABI](../r23c-alt/ABI.md) · [Final suite](../r23c-alt/run/verify-final.txt) · [Reconciled wrapper](../r23c-alt/run/verify-reconciled.txt) · [Raw timing](../r23c-alt/run/benchmark.csv) · [Environment/failure](../r23c-alt/run/environment.txt)

| Resource / result | Observed |
|---|---:|
| Alternate static launcher | 2,317 B |
| Diagnostic-only checkpoint ELF | 2,347 B |
| Reused scalar SHA-256 | 965 B included |
| Each selected ELF | 1,834 B unchanged |
| Added shared runtime libraries | 0 |
| Final retained suites | 3 × 3,930 = 11,790 assertions |
| Single-bit-at-each-byte executable mutations | 3,668 per suite, 11,004 executions across 3 |
| Post-seal source substitutions | 12 per suite, 36 total |
| External direct seal mutation denial | 36 per suite, 108 total |
| Matched performance pairs | 320 (640 launches) |
| Live memory observations | 96 (3 × 32) |

Launcher SHA-256 `4ef95ec064ea70d8ec610597bfb74e185e2633a939809ab9b000c29c64a1ce4a`; diagnostic SHA-256 `4f306ea6f05fca270f650ef7804fb625324bffde92035905827bdae8a19320ae`. Byte-identical ELF and hex rebuild. The production launcher has a single RX page-rounded PT_LOAD and non-executable stack; no PT_INTERP or dynamic dependencies. Total executable files for one selected target + alternate launcher: 4,151 B (two targets + launcher: 5,985 B), excluding docs/kernel/runtime test tools.

## Independent scope and safety boundary

Literal x86-64 instruction bytes and rel32 packing, unchanged native SHA module. Open confined fixed profile-relative path via O_PATH, stat type before readable procfs open and recheck identity, exact copy and EOF, close source. memfd created executable with CLOEXEC and sealing allowed, write bounded 1,834-byte image, add and check four standard seals, reread sealed image and require pin, execute identical descriptor using execveat with fixed argv and empty environment. No path fallback. Verified valid, missing and malformed journal status/output independently from directly executed unchanged storage apps. Every byte offset in both executable images flipped once and rejected; length, mode, hardlinks, symlinks, FIFO, directory, swapped targets, invalid selectors/root and closed standard descriptors denied. Valid storage journal checked unchanged.

External harness watched diagnostic checkpoint STOP after sealed readback/hash; observed exact memfd bytes and seals, attempted actual pwrite and both truncate directions (EPERM), overwrote source inode, renamed source and created replacement pathname or substituted symlink, and resumed exact intended component. A separate production process was observed executing from the memfd while blocked writing a 32-record snapshot, with empty environment and no inherited memfd descriptor. External procfs measurements sampled these live processes. The diagnostic has only one extra native stop checkpoint, not included in profile. A preliminary fixture failed because Python fcntl lacked F_GET_SEALS; replaced with Linux constant 1034. An independent hex rebuild initially could not use xxd (not installed); Python hex serialization succeeded. No compiler or assembler; no source-language instruction generation. Final claims use the three retained raw memory series and final two timing repeats, not superseded preliminary measurements.

**Do not replace canonical R23-C:** alternate only launches two read-only storage readers; canonical supports six components, uses stricter 0x3f seals, mode 0500, no-new-privs and non-stdio descriptor cleanup. The alternate does not implement those extra invariants. It is additional evidence for per-byte pinned identity and resource measurement, not equivalent security or faster/better overall launcher. No direct canonical-vs-alternate timing comparison.

## Matched timing results

Each cell uses 40 randomized direct/alternate pairs, fresh process launch, same exact valid 1- or 32-record journal and output, tmpfs on Debian lab. Child CPU includes both launcher and exec target. Startup-to-first stdout byte measured only for snapshot; check has no output. Data includes 640 correctness-checked timed launches. All eight alternate wall and CPU medians are slower than direct; this is verified-launch cost relative to weaker direct execution, not a speed win.

| Repeat | Records | Operation | Direct wall ms | Alternate wall ms | Direct CPU ms | Alternate CPU ms | Direct first byte ms | Alternate first byte ms |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 1 | check | 0.284 | 0.320 | 0.168 | 0.226 | — | — |
| 1 | 1 | snapshot | 0.268 | 0.327 | 0.153 | 0.229 | 0.228 | 0.294 |
| 1 | 32 | check | 0.339 | 0.409 | 0.219 | 0.305 | — | — |
| 1 | 32 | snapshot | 0.520 | 0.723 | 0.300 | 0.434 | 0.353 | 0.487 |
| 2 | 1 | check | 0.277 | 0.345 | 0.185 | 0.219 | — | — |
| 2 | 1 | snapshot | 0.287 | 0.366 | 0.151 | 0.250 | 0.244 | 0.303 |
| 2 | 32 | check | 0.398 | 0.506 | 0.250 | 0.334 | — | — |
| 2 | 32 | snapshot | 0.408 | 0.472 | 0.269 | 0.324 | 0.290 | 0.334 |

## Live memory

Three retained series, 6 stopped diagnostic runs per selector and 10 live output-blocked target runs per build per series. RSS/PSS medians coincide in these observations (KiB). These are sampled resident values, not peak during startup, full installed footprint, or guarantee of lower memory. Different argv/env and page fault placement can affect the few-page differences.

| Series | Diagnostic check | Diagnostic snapshot | Direct target snapshot | Sealed target snapshot |
|---|---:|---:|---:|---:|
| Final | 20 | 18 | 148 | 144 |
| Wrapper repeat | 20 | 20 | 148 | 142 |
| Reconciled | 20 | 20 | 148 | 140 |

Raw [final](../r23c-alt/run/memory.csv), [wrapper repeat](../r23c-alt/run/repeat/memory.csv), [reconciled](../r23c-alt/run/reconciled/memory.csv). 4096-byte scratch and reused SHA workspace do not imply RSS. The kernel may deny executable memfd or sealing in other deployments; no fallback; no physical machine telemetry, mount-crossing fixture, runtime sandbox, signature, global profile atomics, physical durability, real listener acceptance, or production claim.

Next: retain canonical R23-C and proceed with **R23-D signed laboratory SDK envelope**; do not advance OS until framework acceptance. No new live model token or generation timings were observed.
