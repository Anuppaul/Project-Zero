# R22-S2-REPLICA — independent resource and role replication

[Report](../research/R22-S2-REPLICA.md) · [Frozen plan](PLAN.md) · [Verification](run/verify.txt)

Both binary hashes exactly equal [canonical R22-S2](../r22s2/SHA256SUMS); the canonical milestone and roadmap remain unchanged. This directory preserves the separate verification and timing attempt, including the original external test harness. Prefer canonical S2 acceptance tests (its repaired regression avoids the known stale worker selection race).

Same R22-Q signed wire and authority record as S1. Two literal-byte Linux x86-64 ELFs:

- `authority-handoff CONTROL_FD ROOT_FD a|b QUERY_UID ADVANCE_UID` — verified trusted native Unix FD handoff.
- `authority-service LISTEN_FD ROOT_FD a|b QUERY_UID ADVANCE_UID` — implemented, reconstructed; actual listener acceptance still pending (AF_UNIX stream socket creation denied EPERM in this lab).

Each role is a decimal UID in 0..4294967294 (one to ten digits). Equal UIDs intentionally allow both operations, equivalent to S1's policy; unequal UIDs separate privileges. There is no wildcard. Set at startup; caller owns endpoint, FD provisioning, role and deployment configuration. Kernel SO_PEERCRED UID must match at least one role to admit a connection. After exact wire and deployment/operation check, the worker compares the same UID against the operation role. Unauthorized requests close without signed response before acquiring the root lock or touching active/stage records. An advance role still requires a separately signed exact valid transition. A peer with both roles can do both. Handoff peer credential refers to socket creation, not later FD recipients; broker must be trusted. No production key custody, remote service, same-UID isolation, actual cross-UID process or physical storage guarantee.

Same inherited blocking connected stream and trusted SOCK_SEQPACKET FD handoff, 0700 private root, exact 64-byte public **test** response secret on stdin and process lifecycle as [S1](../r22s1/README.md). The native implementation retains S1's single-worker, 5s child deadline and 6s parent poll bound, including the existing EINTR and blocking I/O limitations.

```sh
bash r22s2-replica/verify.sh
python3 r22s2-replica/bench.py
# Only on a host that permits named Unix stream sockets:
python3 -u r22s2-replica/test.py listener
python3 -u r22s2-replica/regression.py listener
```

Python is used only for literal-byte layout/rel32 packing and external test/benchmark orchestration. No compiler or assembler generates native instructions. The regression fixture is the S1 harness with both CLI roles set equal; original S1 is retained as the benchmark baseline.
