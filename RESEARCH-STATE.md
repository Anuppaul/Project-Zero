# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`93c6403fbe82c70455c4bb01aa34ab928f7e6feb` (R22-E).
This checkpoint belongs to the R22-F publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-F native bounded same-process nonblocking progress lab verified |
| Verified | 16 simultaneous 1 MiB streams, 9 size boundaries, 4 fragmented sessions, 4 mixed healthy peers, 15 malformed + one mixed malformed peer, 2 stalled peers, raw ABI guards and four R22-E clients; prior R22-E regression passed |
| Benchmarks | 144 matched four-way groups, 576 timed batches, 1,080 receiver launches; all 12 wall and CPU median cells win vs both C mux builds; mixed process comparator including large-stream loss; 40 memory observations |
| Evidence | [Report](research/R22-F.md), [tests](r22f/run/tests.txt), [summary](r22f/run/summary.csv), [hashes](r22f/SHA256SUMS) |
| Dependencies | Linux x86-64, exact frozen R22-D2 bootstrap/SDK, kernel auxv/vDSO or clock syscall fallback, broker AF_UNIX streams; no shared user-space library |
| Limitations | Cooperative same-process state, not hostile code isolation. Receipt only in-memory validation; deferred local output not durable. Prior same-UID/broker trust, foreign-UID and abstract listener gates open |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-E](research/R22-E.md) framed byte transfer; [R22-B](research/R22-B.md) deadlines; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-F1 profile and optimize large-stream multiplexing vs frozen 4 KiB engine, C and process-per-session baselines; preserve bounded work/deadline/EOF/fairness and compare mixed sizes plus 8/16 sessions |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
