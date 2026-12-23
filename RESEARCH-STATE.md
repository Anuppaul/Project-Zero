# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`4ae2ae1e572b8edc6c18b4a1315f9c6acd2e4fb1` (R22-G-ALT reconciliation; canonical experiment parent R22-G).
This checkpoint belongs to the R22-G1 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-G1 selected 64 KiB private bounded client, public R22-G unchanged |
| Verified | Both candidates passed frozen wire, malformed, fairness and native interop suite, guarded cap boundary and actual-count partial send/EAGAIN; frozen public raw ABI and artifact hashes verified |
| Benchmarks | 168 six-way groups, 1,008 batches, 2,064 launches; 16-large repeat 2 throughput +36.66% vs frozen; all 10 large/mixed wall medians beat frozen and R22-E; 14/14 wall and CPU vs C; 120 memory observations |
| Evidence | [Report](research/R22-G1.md), [tests](r22g1/run/tests.txt), [summary](r22g1/run/summary.csv), [hashes](r22g1/SHA256SUMS) |
| Dependencies | Linux x86-64, exact frozen R22-D2 bootstrap/SDK; no shared user-space library. New experimental client ABI, original server components unchanged |
| Limitations | Local source/sink outside network deadline, in-memory receipt not durable/authenticated. Tiny-cell losses, ptrace profile blocked, paired hash attribution unmeasured, foreign UID/abstract listener gates open |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-H versioned integrated networking SDK catalog/compatibility harness, independent native fixture, negative and regression tests; profile separately on suitable host |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
