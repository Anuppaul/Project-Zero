# R23-K-V — procfs-independent synchronized native staging

**Lab verified; synchronized private staging and explicit recovery only.** 61,816-byte static literal-byte x86-64 ELF derived from frozen KI, whose exact embedded KH stage creator is replaced with KU. KU itself embeds the separate pinned KT FD verifier and retains all signed inputs and installed B/C tools unchanged. Old KI on-disk transaction protocol intentionally retained: same lock, workspace, PZKI001 marker, retired/quarantine name scheme, file and directory sync order, no-replace rename and acknowledgement boundaries. Compatible recovery is verified across versions; no active publication. [ABI](../r23kv/ABI.md).

| Measurement | Result |
|---|---:|
| Transaction/recovery assertions | 72 |
| Interruption/no-replace trials | 60 |
| Lifecycle consumer and explicit fsync-error assertions | 32 |
| Signed mutation/refusal/recovery cases | 2,368 |
| Four-way parity/authority/chroot groups | 87 |
| Total new case groups/assertions | 2,619 |
| Prior retained case groups/checks | 6,035 |
| Cumulative retained case groups/checks | 8,654 |
| Matched fresh launches | 480 |
| Frozen KI size | 55,202 B |
| KV native size | 61,816 B |
| C -O0 size | 76,264 B |
| C -O3 size | 76,264 B |

Reused KI test logic against KV production and separately instrumented probes, including real SIGKILL at all tracked sync checkpoints, production direct-child death, actual one-byte partial KU file, no-replace collisions, malformed markers, busy lock, ACK failure, every bit of the 256-byte envelope, 300 payload bit mutations and 20 multi-bit mutations. Retained consumer lifecycle interoperability is tested in normal host namespace (not procfs-free downstream). Seven explicitly injected fsync failure checkpoints retain data at corresponding boundaries. Four-way differential tests create exact stages, test malformed input, cross-recover every implementation's marked residue with every other implementation, preserve unknown contents, verify lock contention and uncertain acknowledgement. Probe verifies exact sealed KU bytes and all six seals. Real seccomp fchdir denial: KV succeeds while KI refuses; deny fsync, renameat2, openat2, memfd_create, execveat or recvmsg: KV refuses without final stage and preserves valid marked residue for quarantine. Actual user-namespace chroot: no procfs or signature libraries refuses safely, recovery works without libraries; provision loader/libc/libsodium (2,596,384 B) and KV plus both C variants create exact synchronized private stages; KI refuses but recovery remains usable. All four refuse malformed records and recover in the chroot. [Cases](../r23kv/run/) · [Verification](../r23kv/run/verify.txt).

## Matched conventional comparison

Two repeats, 20 rotating groups per workload, four implementations, identical FD authority, signed record, stage acceptance, fresh process launch and recovery fixture. C is an independently implemented conventional outer transaction coordinator, with same exact KU seed as KV (not an all-C inner pipeline). Both C binaries are stripped and dynamically linked. External creation of recovery fixtures and validation/removal of resulting stages occur outside the timed region. Median wall milliseconds:

| Workload | KI R1/R2 | KV R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|---:|
| Healthy | 13.576 / 13.641 | 13.320 / 15.794 | 13.987 / 13.645 | 14.390 / 13.894 |
| Bad signature | 3.966 / 4.381 | 3.759 / 3.975 | 4.770 / 4.260 | 5.292 / 4.770 |
| Recover | 1.594 / 1.887 | 1.693 / 1.683 | 2.077 / 2.434 | 2.307 / 2.266 |

Healthy CPU medians (ms): KI 11.651/11.655, KV 12.188/13.050, C -O0 12.377/12.250, C -O3 13.174/12.844. KV is 18.94% smaller than both C binaries excluding their external library footprint; 11.98% larger than KI. Healthy speed is mixed: KV wins against both C variants in repeat 1, loses in repeat 2. KV faster on both rejection and recovery repeats in this run. Wait4 RSS includes external preexec harness and is not runtime-only memory; no memory advantage claim. [Samples](../r23kv/run/benchmark.csv) · [Summary](../r23kv/run/bench-summary.txt).

## Boundaries / next

Trusted stable same-UID namespace, KT second-name-open side-effect limitation, local marker (not cryptographic authentication), no automatic rollback or purge, no active publication. A completed top-level private stage can remain after sync/acknowledgement error; explicit recovery quarantines only identity-valid workspace. Sync requests and real process-crash evidence are not physical power-cut durability. Downstream lifecycle and installed B/C still need procfs; signature libraries remain. Production gates open.

Next proposed R23-K-W: isolate procfs-independent native lifecycle stage verification in a KD-derived variant, retaining exact signed tools, canonical status/activate/recover/rollback policy and stable namespace boundaries. Verify a true no-procfs chroot before integrating KV and the new lifecycle into KJ-derived install. Preserve frozen KD/KJ. Signature-library retirement separate.
