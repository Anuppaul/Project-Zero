# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`f79e6b3380189e5ee1377085a64eb3024ffd2513` (R22-D2).
This checkpoint belongs to the R22-E publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-E independent native framed binary transfer with self-loading SDK lab verified |
| Verified | 11 boundary and 29 malformed wire cases per build, 6 mixed cross-pairs, 8 concurrent isolated sessions, 3 deadline cases per build, exact receiver output/receipt |
| Benchmarks | 240 matched three-way groups, 1,440 timed child launches; all eight wall and CPU medians favor native vs dynamic and static C; separate 180 startup launches and 60 live memory observations |
| Evidence | [Report](research/R22-E.md), [tests](r22e/run/tests.txt), [summary](r22e/run/summary.csv), [hashes](r22e/SHA256SUMS) |
| Dependencies | Linux x86-64, kernel auxv/vDSO or syscall fallback, AF_UNIX connected stream from broker; static native ELF and no user-space shared library |
| Limitations | Broker creation-time credentials, same-UID trust, optional PID pin; not cryptographic or remote auth. Abstract listener blocked by EPERM; actual foreign UID socket negative test unavailable. Synthetic decisions are not substitute evidence |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-B](research/R22-B.md) absolute deadline, [R21-C2](research/R21-C2.md) storage four benchmark losses reversed; all legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-F bounded same-process multiplexed network sessions, nonblocking progress, independent deadline/error state, fair backpressure; compare process-per-session and equivalent C |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
