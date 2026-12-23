# R22-S2 — independent native authority UID roles

[Report](../research/R22-S2.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

Both native Linux x86-64 ELFs use the same R22-S1 supervisor and R22-Q signed wire protocol with a revised CLI:

```
authority-handoff CONTROL_FD ROOT_FD a|b QUERY_UID ADVANCE_UID
authority-service LISTEN_FD ROOT_FD a|b QUERY_UID ADVANCE_UID
```

Both UID arguments are mandatory exact decimal values from 0 to 4294967294. Equal values explicitly permit both operations (S1 behavior). Distinct values allow only the operation assigned to that UID. The kernel SO_PEERCRED UID must match at least one role before a worker forks; the worker checks this stored credential against the request operation before validating the advance signature or locking/reading/changing authority state. Unauthorized operations close without a signed reply. Authorized advances still require independently signed tickets and exact sequence transitions. Query-only peers cannot advance even with a valid ticket.

The same trusted FD broker, private root, inherited descriptor, response-key stdin, process supervision and deadlines as [S1](../r22s1/README.md) apply. The broker must deliver genuine peer-connected FDs. A socket's SO_PEERCRED refers to the original connection endpoint, not a later descriptor recipient. Test keys are public and not deployment credentials.

```sh
bash r22s2/verify.sh
python3 r22s2/bench.py
# On a permitted host:
python3 -u r22s2/test.py listener
```

Handoff is lab verified using the real calling UID against distinct configured role values. Distinct live UID processes and real listener acceptance have not been demonstrated; the host denies creation of AF_UNIX SOCK_STREAM sockets. No production authorization, key custody, remote service, or physical durability claim.
