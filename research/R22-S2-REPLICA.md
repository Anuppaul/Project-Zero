# R22-S2-REPLICA — independent replication and resource observations

Parent 37ee430306de3cf72ff2a049b3e53a7de217d20f (R22-S1). Independently implemented and tested while canonical R22-S2 was being published; reconciliation parent 44b941721bf5a2198b41681d849bc27484c7b0dc. Both executable SHA-256 values and both hex-file SHA-256 values exactly match the [canonical R22-S2 manifest](../r22s2/SHA256SUMS). This is replication of identical machine bytes, not an alternate native implementation or an advancement beyond canonical S2.
[Frozen plan](../r22s2-replica/PLAN.md) · [CLI/reproduce](../r22s2-replica/README.md) · [Verification](../r22s2-replica/run/verify.txt) · [Hashes](../r22s2-replica/SHA256SUMS).

## Result and security boundary

Two 12,472-byte native x86-64 ELFs, both rebuilt bit-identically from literal instructions, unchanged Q wire/record layout and S1 signature, root, worker and deadline code. No compiler/assembler or source-language executable instruction generation. Python writes literal bytes, relocations, ELF metadata and external oracle/tests. S1 and used prior Q/R/R2 binaries checked against their manifests; S1 rebuilt exactly. Initial local S1 reconstruction lacked historical layout imports, then retrieved the frozen dependencies from the pinned parent and rebuilt successfully; no native failure attributed to that missing checkout.

```text
SO_PEERCRED (connected FD)
   | UID == QUERY_UID or ADVANCE_UID ?  no -> close before fork
   v
 native worker, exact request/deployment/op
   | query -> require QUERY_UID -> validate empty query payload -> root lock
   | advance -> require ADVANCE_UID -> verify signed ticket -> root lock
   | other/unauthorized -> close, no signed reply
   v
 unchanged authenticated state machine and signed response
```

The query and advance roles are independent exact decimal CLI parameters; both may explicitly match one UID. No UID comes from the request payload. Wrong role fails before signature checking for advances, before acquiring a root lock, and before reading or changing active/stage records (an independent root directory FD is opened earlier). The role gate is not a substitute for separate signed transition authorization.

188 new policy assertions across both deployments and 278 S1 equal-role regression assertions (466 total). Native exact signed wire checks against an independent Python Ed25519 oracle, actual kernel credential matching/mismatch against configured values, empty and populated state, legitimate signed unauthorized next/stale/skip tickets, altered/truncated/extended frames, wrong deployment and unknown op, invalid CLI role values, equal-role compatibility. Denied requests left entry set, bytes, inode, mode and mtime unchanged, including an existing stage sentinel. With an independently held root flock, denied signed advance completed under 2 seconds, showing denial before lock in tested cases. Advance-only could commit but could not query; query-only could query but could not commit; neither-role also closed incomplete wire. The historical S1-derived regression harness here passed twice, but the canonical S2 report records a stale-worker selection race in its initial harness and repairs it with explicit idle barriers. Prefer the canonical regression for future acceptance. S1 regression covers R1 cache and R2 native apps, repeated/queued connections, worker kill/deadline, supervisor timeout/shutdown and key negatives.

Role tests use the actual kernel UID and different configured policy UIDs; there is **no separate UID process identity or UID-namespace validation**. Handoff broker is trusted and SO_PEERCRED refers to socket creation, not a later FD recipient. AF_UNIX SOCK_STREAM creation again returned EPERM; [listener probe](../r22s2-replica/run/listener-blocked.txt). Listener code and hashes are published, not end-to-end listener acceptance. No confidentiality, dynamic policy changes, remote service, production key custody, continuous revocation, physical storage durability or OS claim.

## Matched performance

The concurrent canonical run reported contrary steady wall and CPU results for the identical executable. Timing runs are separate, not directly paired across runs; concurrent activity may have affected results and exact temporal overlap is unverified. Do not interpret these measurements as an optimization win. Retain canonical benchmark and all failure evidence unchanged.

180 matched steady-operation pairs (360 native transactions), 45 advances and 45 queries per variant/repeat, identical prior S1 and S2 equal-role configuration, reversed variant batch order, tmpfs. All exact outputs and active state checked. Wall scope includes broker FD handoff, native client launch, native fork worker, transaction wire and signature work; persistent supervisor startup outside per-operation wall samples. Batch reaped child CPU includes supervisor startup, client and worker CPU and teardown; excludes Python process CPU. This is an authorization addition, not a controlled proof of speedup; small timing variation is retained.

| Repeat | Operation | S1 wall median ms | S2 wall median ms |
|---:|---|---:|---:|
| 1 | Advance | 2.960 | 2.593 |
| 1 | Query | 2.122 | 1.819 |
| 2 | Advance | 3.035 | 2.787 |
| 2 | Query | 1.876 | 1.897 |

| Repeat | S1 child CPU ms (90 ops) | S2 child CPU ms (90 ops) |
|---:|---:|---:|
| 1 | 267.267 | 237.725 |
| 2 | 266.496 | 245.939 |

Startup-to-first authenticated absent-state query includes native service launch, key provisioning, client launch and exact signed query transaction, not standalone loader time. 30 matched pairs (60 startups) in alternating order, separate from steady timing.

| Repeat | S1 startup-to-first-query median ms | S2 ms |
|---:|---:|---:|
| 1 | 1.986 | 1.811 |
| 2 | 2.064 | 2.436 |

S2 improved 3/4 steady wall medians and both batch child CPU measurements, but repeat 2 query and startup medians were slower. No general speed or repeatable startup improvement claim.

## Footprint and memory

| Artifact or measurement | S1 | S2 |
|---|---:|---:|
| Each supervisor executable | 12,472 B | 12,472 B |
| Resolved installed runtime dependency files total | 2,596,384 B | 2,596,384 B |
| Parent idle median VmRSS | 778 KiB | 776 KiB |
| Parent active median VmRSS | 778 KiB | 776 KiB |
| Blocked worker median VmRSS | 130 KiB | 128 KiB |

Direct DT_NEEDED: libsodium.so.23 (375,496 B), transitive libc.so.6 (1,995,216 B), interpreter ld-linux-x86-64.so.2 (225,672 B); sum counts distinct installed files, not mapped pages, packages or incremental disk consumption. No additional dependency. 60 /proc status observations, ten per variant/scope, sampled idle parent, active parent and live worker blocked on partial input. All observed VmSize 2,804 KiB. RSS is reported by the sandbox kernel and includes shared pages; do not sum as unique RAM or infer peak transaction memory. PSS, private mappings and physical desktop memory remain open. No model generation time or token telemetry measured.

Raw: [transactions](../r22s2-replica/run/transactions.csv) · [batch](../r22s2-replica/run/batch.csv) · [medians](../r22s2-replica/run/summary.csv) · [startup](../r22s2-replica/run/startup.csv) · [memory](../r22s2-replica/run/memory.csv) · [environment](../r22s2-replica/run/environment.txt). [Verification](../r22s2-replica/run/verify.txt) and [benchmark runner](../r22s2-replica/bench.py).

## Next bounded milestone — unchanged from canonical S2

R22-S3: independently test unexpected supervisor death, worker/orphan cleanup and recovery at before/after-publication boundaries; improve absolute supervision deadline if measured interruption/lifetime tests reveal a defect. Preserve listener and cross-UID tests as blocked pending permitted host; no production gate advanced. Existing physical Ubuntu, QEMU power-cut, AI integration and production release gates remain open. OS remains last.
