# R28-BZ: Enforced native resource profiles and failure recovery

Actual external prlimit kernel soft/hard readbacks on frozen native dispatcher/sealed memfd. Normal 64 MiB AS/4 MiB FSIZE/512 FD/2 CPU seconds/zero core profile admits 1 MiB build and inspect. Four constrained refusals (2 MiB AS, 512 KiB FSIZE, 128 FD, blocked-input owned-child 250 ms deadline); four exact bounded rebuild/inspect recoveries, unchanged authority and exact lab fixture. Nine scenario groups, 10 evidence groups, fresh replay. CPU exhaustion and cgroup hard limit not qualified; external lab only, no delivered runtime or managed change.

- [Scope and replay](../r28bz/README.md)
- [Observed results](../r28bz/observation.json)
- [Verification](../r28bz/verify.txt)
- [Owner boundary](../r28bz/OWNER.md)

Next: new non-frozen direct-machine-code fixed-authority resource guard with bounded outcome reporting. Production NOT_ACCEPTED.
