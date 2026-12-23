# R22-S1 — persistent native authority supervisor

[Report](../research/R22-S1.md) · [Plan and scope amendment](PLAN.md) · [Verification](run/verify.txt)

Two literal-byte Linux x86-64 ELFs, same worker and supervisor:
- `authority-service LISTEN_FD ROOT_FD a|b UID`: inherited AF_UNIX SOCK_STREAM listening socket, exclusively provisioned by caller. **Listener end-to-end acceptance pending**: laboratory socket creation denied EPERM.
- `authority-handoff CONTROL_FD ROOT_FD a|b UID`: inherited connected AF_UNIX SOCK_SEQPACKET control socket. **Lab verified**. Trusted local broker passes one blocking, connected AF_UNIX stream FD using one-byte C packet with one SCM_RIGHTS descriptor. Extra/truncated/malformed descriptors are closed/rejected; invalid/nonblocking socket denied. Broker is trusted to supply genuine connected peer sockets: SO_PEERCRED identifies the socket peer at connection/socketpair creation, not a subsequent FD recipient. No claim of a network-facing service.

Both read exactly 64 bytes of matching libsodium response key from stdin, then EOF. Native public pin and sign/verify proof checked; process nondumpable. Public test keys only in harness; do not use them in deployment. No production key custody, swapping/locking, full process isolation or separate administrative trust proven. ROOT_FD must point to private 0700 euid-owned directory; caller must configure dedicated root/deployment and not share listener/control with unrelated processes. Parent sets inherited listener/control OFD nonblocking (affects equivalent duplicate FD); passed transaction streams must be blocking.

Configured UID is exact decimal 0..4294967294. Kernel SO_PEERCRED is checked before fork. Authorized peer may query or submit an independently signed advance ticket; per-operation UID roles not yet supported. Parent serializes one native fork worker at a time, uses pidfd and signalfd, reaps after completion; five-second Q worker deadline plus six-second parent poll deadline. SIGINT/SIGTERM kill/reap active child before shutdown. Handoff EOF shuts down idle supervisor. Parent death signal plus PID comparison in child prevents ordinary orphan race (unexpected parent death is not tested). Blocking kernel I/O can delay termination; EINTR restarts poll. Exit 0 orderly shutdown, 1 malformed CLI, 4 setup/fatal supervisor failure. Worker failures close connection; query on new connection to recover uncertain ACK. Endpoint lifecycle is caller's responsibility.

```sh
bash r22s1/verify.sh
python3 r22s1/bench.py
# Only in environment where AF_UNIX listening sockets are permitted:
python3 -u r22s1/test.py listener
```

Native Q wire/state protocol unchanged. R1 cache and R2 consumers successfully operate over broker-supplied connections. The external Python fixture provisions sockets and test keys, sends descriptors and checks independent receipts/signatures; it is not the native transaction worker.
