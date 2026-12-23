# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`50b6e336a3a7134bdb60582b56619359e1b57274` (canonical R22-G).
This checkpoint includes supplemental R22-G-ALT; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-G reusable native nonblocking client and single-process mux app lab verified |
| Verified | 975-byte raw ABI, guarded readonly source, send/read EAGAIN, exact receipt+EOF, staggered deadlines; 16 maximum-size sessions, 18 malformed receipt fixtures, 3 stalled peers, 7 invalid source and 7 invocation cases per build; actual R22-E/F/F1 interop and 16 x 1 MiB end-to-end R22-F1; prior regression passed |
| Benchmarks | 168 matched four-way groups, 672 batches, 1,728 client launches; native wins all 14 wall and CPU medians vs both C mux builds; mixed R22-E process comparison, 6/14 wall and 10/14 CPU wins; 80 memory observations |
| Evidence | [Report](research/R22-G.md), [tests](r22g/run/tests.txt), [summary](r22g/run/summary.csv), [hashes](r22g/SHA256SUMS) |
| Dependencies | Linux x86-64, exact frozen R22-D2 bootstrap/SDK; no shared user-space library. New experimental client ABI, original server components unchanged |
| Limitations | Exclusive broker FD and trusted caller buffers; local source/sink outside network deadline, in-memory receipt not durable/authenticated. Process comparison losses, foreign UID and abstract listener gates open |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G and R22-G1 remain selected. |
| Prior verified | [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-G1 profile and optimize client large-stream multiplexing (paired hash candidate), preserve public ABI plus bounded work, receipt/EOF/deadline/fairness; compare frozen/C/process at 1/8/16 and mixed loads; retain failures |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
