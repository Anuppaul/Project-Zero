# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`5cba07085ee022dbdc829197e383410246fd7f00` (R22-B).
This checkpoint belongs to the R22-C publication commit; verify its
commit and file tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-C strict versioned local protocol and peer policy; inherited Unix stream verified |
| Verified | Per build 81 valid, 297 malformed and 30 trust/descriptor/invocation cases; four native/C pairs, 640 synthetic direct policy decisions; R22-B regression passes |
| Benchmarks | Two matched runs, 864 exchanges, 1,728 timed launches; native beats both C variants in all 8/8 repeated median cells each for startup, exchange, end-to-end, child CPU |
| Evidence | [Report](research/R22-C.md), [tests](r22c/run/tests.txt), [run 1](r22c/run/summary.csv), [repeat](r22c/repeat/summary.csv), [hashes](r22c/SHA256SUMS) |
| Dependencies | Static Linux x86-64 syscalls, AF_UNIX stream, kernel SO_PEERCRED, monotonic clock; external test Python/GCC only |
| Limitations | Broker creation-time credentials, same-UID trust, optional PID pin; not cryptographic or remote auth. Abstract listener blocked by EPERM; actual foreign UID socket negative test unavailable. Synthetic decisions are not substitute evidence |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-B](research/R22-B.md) absolute deadline, [R21-C2](research/R21-C2.md) storage four benchmark losses reversed; all legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-D reusable versioned native network deadline/credential/span context ABI, independent native fixtures, negative tests, matched C measurement. Run abstract and actual cross-UID acceptance on suitable host |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
