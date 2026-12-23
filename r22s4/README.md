# R22-S4 — explicit native broker identity and control admission

[Research](../research/R22-S4.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

Handoff CLI (Linux x86-64):

```
authority-handoff CONTROL_FD ROOT_FD a|b QUERY_UID ADVANCE_UID BROKER_PID BROKER_UID BROKER_GID
```

Broker PID must be a positive signed 32-bit integer, UID/GID exact decimal 0..4294967294. All three are mandatory. Startup pins the kernel SO_PEERCRED tuple on the inherited connected AF_UNIX SOCK_SEQPACKET control endpoint, before reading response key; mismatch exits 4. Native SO_PASSCRED then requests kernel SCM_CREDENTIALS on each packet. A one-byte C packet with exactly one SCM_RIGHTS descriptor must carry the same pinned PID/UID/GID; malformed or mismatched packets are rejected and installed descriptors closed. A credential-only zero-length packet is not EOF. Genuine EOF or fatal control failure terminates supervisor. The broker must either enable SO_PASSCRED on the receiving endpoint **before** queuing packets, or wait until the option is enabled; packets queued without credentials are not trusted.

Per-operation transaction credentials, signed protocol, native timerfd, parent-death handling, private root, key input and deployment constraints from [S3](../r22s3/README.md) and [S2](../r22s2/README.md) remain unchanged. The listener binary and CLI are byte-identical to S3; no broker applies to this variant. The real listener still requires a permitted host.

```sh
bash r22s4/verify.sh
python3 r22s4/bench.py
python3 r22s4/resources.py
```

Linux credential semantics are namespace-relative. The broker must be trusted; a privileged sender may supply explicit kernel-authorized credentials, PID reuse remains possible without a lifetime-bound process handle, and transaction SO_PEERCRED reflects connection creation rather than subsequent descriptor recipients. No claim of production-grade identity, secret custody, physical durability or protection from compromised privileged broker.
