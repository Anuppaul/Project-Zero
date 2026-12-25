# R23-K-G — native read-only signed admission-to-index orchestration

**Lab verified** against parent `c83f5f0268a0e0507cf94f6c898fffdb3bad8825`. [Native and reproduction](../r23kg/) · [ABI](../r23kg/ABI.md) · [Plan](../r23kg/PLAN.md).

## Hypothesis and implementation

One direct-byte coordinator can carry signed release authority through the existing admission, independent archive consumer, GZIP decoder and USTAR validator as immutable snapshots, without the external stage-writing orchestration. No filesystem extraction or stage publication. The selected contract is one atomic Unix SEQPACKET receipt with the exact TSV index plus the same sealed decoded TAR descriptor KF validated, rather than a detached index or a path reference.

```
signed record (stdin)
   -> E admission / exact private SCM_RIGHTS + EOF
   -> sealed record -> E consumer selector 1
   -> sealed 41,012 B gzip -> KE decoder
   -> sealed 194,560 B TAR -> KF validator
   -> sealed 1,040 B index + compare pinned index
   -> atomic index + SCM_RIGHTS(TAR FD) to connected peer
```

The coordinator embeds exact verified four ELF bytes (24,176 B total); each is written to executable memfd, chmod 0500, sealed 63, execveat with empty environment. No executable-path reopen, no shared state or on-disk stages. Data memfds use MFD_NOEXEC_SEAL, mode 0400, full 63 seals and length checks. Final TAR offset rewound. The transmitted access mode remains O_RDWR but content writes/growth/shrink/writable mappings and adding execute permission are denied by seals. Output only after all children complete successfully, exact ancillary/EOF and intermediate length/seal checks and index identity. No index/FD on ordinary refusal, including full socket queue and closed peer. Require standard FDs open and closed extra inherited authority before processing. Child parent-death signal and parent identity check; pidfd + sticky single 10-second CLOCK_MONOTONIC timerfd poll. Direct child failure/timeout killed/reaped where applicable. Final deadline check precedes nonblocking sendmsg. No hard arbitrary kernel-I/O deadline or revocation after successful atomic send.

## Provenance and footprint

| Item | Bytes |
|---|---:|
| Full new static coordinator ELF | 28,982 |
| E admission reused | 4,272 |
| E consumer reused | 4,272 |
| KE decoder reused | 3,533 |
| KF reader reused | 12,099 |
| All reused executable bytes | 24,176 |
| Additional coordinator/header/receipt/names | 4,806 |
| Installed libsodium, libc and loader (unique files, lab) | 2,596,384 |

ELF SHA-256 `9250a843e00192c8b65c33cac5bb5d4d5b7befabe3ac43fa48c5f93db43b5938`. Direct literal instructions, constant packing and rel32 only; preexisting component sizes and hashes pinned at layout. Rebuilding production without optional test checkpoint gives byte-identical ELF. No assembler/compiler, no Python runtime for final workflow. Parent static; existing E children dynamically link trusted loader/libc/libsodium.so.23 (225672, 1995216, 375496 bytes in lab). This is dependency file footprint, not process memory. Public lab signing key; not production release authentication.

## Verification

| Primary suites | Count passed |
|---|---:|
| Signed record suite seed 2307 | 2,733 (2,694 native, 39 external) |
| Signed record suite seed 2308 | 2,733 (2,694 native, 39 external) |
| Transport/stream/backpressure | 29 |
| Actual production child kills | 3 |
| Actual production parent kills (orphan SIGKILL checked with open input) | 3 |
| Actual production deadline trials | 2 |
| Test-only downstream/admission child kill checkpoints | 12 |
| Test-only resumed healthy checkpoints | 4 |
| KF differential regression | 1,576 |
| KE differential regression | 2,907 |
| KF signed admission/index regression | 44 |
| **Total primary cases / trials / assertions** | **10,046** |

Two suites each flip every bit of the 256-byte signed envelope (2048 cases), sample 600 payload mutations, vary truncation/overflow, seeded multi-byte mutations and healthy repeats. Verify exact index and sealed descriptor bytes, mode/length/link count/CLOEXEC, refusal on pwrite/grow/shrink/extra seals/writable shared mmap/add-exec. External matched baseline validates a subset; external oracle independently confirms record policy. Fake cwd tools and LD_PRELOAD/LD_LIBRARY_PATH do not substitute embedded code (trusted system loader remains necessary). Live pipe EOF gating, full socket queue, closed peer, wrong transport and extra descriptor closure tested on actual executable. Standalone socket creation was denied by environment; that specific unconnected-case check skipped, not counted. Connected socketpair tests passed. No namespace writes observed.

Ptrace attempt was denied with EPERM before target execution, including strace control. Separate test-only builds use SIGSTOP after child descriptor setup and before exec, check sealed code and prior input FD then kill or resume; all four stages exercised. The production binary is unchanged, with separate actual blocked-admission child kills, parent kills and deadlines. The fault harness initially used unavailable proc task children file then scanned PPid; final parent death check uses subreaper, keeps input writer open and requires actual orphan SIGKILL status. Dynamic loader fd inspection is done after it settles, not during exec startup. No ptrace evidence claimed. Deadline tests record elapsed wall time, not hard arbitrary I/O responsiveness.

[Cases 1](../r23kg/run/cases-1.csv) · [Cases 2](../r23kg/run/cases-2.csv) · [Transport](../r23kg/run/transport.csv) · [Fault trials](../r23kg/run/fault.csv) · [Ptrace refusal](../r23kg/run/ptrace-refusal.txt) · [KF regression](../r23kg/run/kf-regression.csv) · [KE regression](../r23kg/run/ke-regression.csv) · [Prior admission](../r23kg/run/kf-admission.txt) · [Verify script](../r23kg/run/verify.txt). Primary results counted once, independent verify-script rerun not double-counted.

## Benchmark

Debian 13 x86-64 lab. Two repeats × two scenarios × 25 pairs × two implementations = 200 fresh-process launches. Pre-opened source, order alternated, wall includes process/receipt completion; exact receipt and sealed data checked after timing. External baseline uses Python orchestration, same four exact pinned native executables sealed before launch and identical snapshot/receipt policy; it opens pinned source paths and uses subprocess wait rather than the native pidfd/PDEATHSIG protocol. Includes fresh Python interpreter and library imports, not a comparison to optimized native C orchestration. Initial memory sample caught dynamic-loader startup; reran after settling the blocked children for 100 ms.

| Scenario | Native wall medians (ms) | External wall medians (ms) | Native wait4 CPU medians (ms) | External wait4 CPU medians (ms) |
|---|---:|---:|---:|---:|
| Healthy | 6.604 / 6.862 | 49.709 / 46.795 | 6.137 / 6.153 | 45.729 / 43.493 |
| Bad signature | 1.448 / 1.462 | 36.934 / 36.227 | 1.299 / 1.276 | 36.594 / 35.763 |

Ten live observations per implementation while admission child blocked on open stdin (settled for 100 ms). Parent RSS/PSS native 46/46 KiB vs external 11,564/8,825 KiB; admission child native 660/249 vs external 660/246 KiB. These are observed blocked-input values, not peak RAM. wait4 maxRSS includes launch effects; the ~21 MiB equal reported medians are not the native parent's working set. Deadline elapsed 10.017/10.037 s. No general speed/physical hardware claim.

[Raw timing](../r23kg/run/benchmark.csv) · [Summary](../r23kg/run/benchmark-summary.txt) · [Live memory](../r23kg/run/live-memory.csv).

## Next bounded task

R23-K-H: native private stage creation from verified immutable TAR authority, strict safe directory/file creation from the validated catalog and signed tools, independent verification/cleanup. No active publication until separately verified. Current R23-F remains authoritative for stage creation; no generic TAR or signed profile negotiation, physical durability, production signing or production acceptance.
