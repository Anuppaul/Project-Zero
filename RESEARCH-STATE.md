# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`ceb2c98c77b4b699e002bae58dd1bb797c4a9bd5` (R22-D1).
This checkpoint belongs to the R22-D2 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-D2 standalone direct-byte vDSO resolver and SDK bootstrap lab verified |
| Verified | Exact versioned kernel symbol, 75 malformed resolver rejects, 1,000 mutated-image trials, 60 native pairs, live RX mapping and correct bound/zero slot across all modes |
| Benchmarks | 120 matched three-way process-pair groups, 720 child launches; D2 bound startup median slightly slower in both repeats; prior direct-call result retained |
| Evidence | [Report](research/R22-D2.md), [tests](r22d2/run/tests.txt), [summary](r22d2/run/summary.csv), [hashes](r22d2/SHA256SUMS) |
| Dependencies | Linux x86-64, kernel auxv, 4 KiB pages, kernel vDSO LINUX_2.6 or raw syscall fallback, AF_UNIX; native standalone consumers no host dynamic linker/shared library |
| Limitations | Broker creation-time credentials, same-UID trust, optional PID pin; not cryptographic or remote auth. Abstract listener blocked by EPERM; actual foreign UID socket negative test unavailable. Synthetic decisions are not substitute evidence |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-B](research/R22-B.md) absolute deadline, [R21-C2](research/R21-C2.md) storage four benchmark losses reversed; all legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-E independent native framed-transfer application using SDK; multiple isolated sessions, exact malformed and deadline behavior, larger payloads, matched C throughput/CPU/RAM/startup |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
