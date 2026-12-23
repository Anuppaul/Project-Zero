# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`7f6685b240dde2218ab7b723b51017192a35c5ee` (R22-D).
This checkpoint belongs to the R22-D1 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-D1 kernel vDSO clock adapter; bound load-time optimization lab verified |
| Verified | 52 inherited cases each bound/unbound/error fallback; cross-span expiry, clock epoch, closed-peer and fragmented receive; 20 native fallback consumer pairs |
| Benchmarks | 1,920 matched four-way groups, 7,680 transactions; bound wins all eight median cells vs old and C; unbound loses vs old |
| Evidence | [Report](research/R22-D1.md), [tests](r22d1/run/tests.txt), [summary](r22d1/run/summary.csv), [hashes](r22d1/SHA256SUMS) |
| Dependencies | Linux x86-64 syscalls, AF_UNIX, SO_PEERCRED, monotonic clock; optional kernel vDSO, trusted Python host loader for bound mode; standalone native fixtures unbound |
| Limitations | Broker creation-time credentials, same-UID trust, optional PID pin; not cryptographic or remote auth. Abstract listener blocked by EPERM; actual foreign UID socket negative test unavailable. Synthetic decisions are not substitute evidence |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-B](research/R22-B.md) absolute deadline, [R21-C2](research/R21-C2.md) storage four benchmark losses reversed; all legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-D2 direct-byte standalone kernel vDSO resolver/bootstrap, validated ELF symbol discovery, RX sealing and native consumer acceptance; real transport tests on suitable host |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
