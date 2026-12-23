# R22-S5 — lifetime-bound trusted broker and revocation

[Research](../research/R22-S5.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

Handoff CLI and control protocol remain [R22-S4](../r22s4/README.md). After checking the configured SO_PEERCRED PID/UID/GID tuple, the native supervisor requires SO_PEERPIDFD (Linux socket-derived peer process handle) and a successful zero-time liveness poll, before reading the response key. Unsupported kernel or already-dead peer fails closed at setup; no numeric pidfd_open fallback. Retains this handle for lifetime of service and worker. Idle poll and active-worker poll watch it alongside prior sources, prioritize revocation over admission or worker completion, and terminate cleanly after killing/reaping an active worker. Pre-fork check and worker checks after complete read, before stage mutation and before rename fail closed upon observed broker death. No atomic transaction-abort guarantee: death can race the check-to-rename interval, and a previously committed valid ticket is never rolled back. Fresh signed query via a new trusted broker reconciles state after uncertainty.

```sh
bash r22s5/verify.sh
python3 r22s5/bench.py
python3 r22s5/resources.py
```

The broker process must itself create the control connection; later holder PIDs do not become its identity. The handle pins original peer identity, not a later numeric PID lookup. Verified on the available Linux kernel with SO_PEERPIDFD support. No forced numeric PID reuse experiment, unsupported-kernel execution, privileged credential forgery protection, continuous atomic revocation, or physical durability claim. Before startup finishes, key ingestion is still bounded by the existing five-second alarm; no admission during setup. Byte-identical S4 listener remains blocked on real listener tests by EPERM.
