# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`de1dd89e2c261216d7968ccb87f965512274a726` (R22-C-TCP alternate).
This checkpoint belongs to the R22-D publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-D reusable network context, experimental ABI lab verified |
| Verified | 52 direct API cases per build including guards, 20 native consumer pairs and two malformed counterpart rejections; R22-C regression passed supported cases |
| Benchmarks | 960 matched direct-call pairs; optimized C wins all eight median cells, native 9.7–13.3% slower in repeat |
| Evidence | [Report](research/R22-D.md), [tests](r22d/run/tests.txt), [summary](r22d/run/summary.csv), [hashes](r22d/SHA256SUMS) |
| Dependencies | Static Linux x86-64 syscalls, AF_UNIX stream, kernel SO_PEERCRED, monotonic clock; external test Python/GCC only |
| Limitations | Broker creation-time credentials, same-UID trust, optional PID pin; not cryptographic or remote auth. Abstract listener blocked by EPERM; actual foreign UID socket negative test unavailable. Synthetic decisions are not substitute evidence |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-B](research/R22-B.md) absolute deadline, [R21-C2](research/R21-C2.md) storage four benchmark losses reversed; all legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-D1 profile and optimize SDK call path; preserve trust, absolute deadline, exact span and guard tests. Run abstract and cross-UID acceptance on suitable host |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
