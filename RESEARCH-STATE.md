# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`47ea9f0cfcb7403de79d2602f48663b5bcfd1165` (R22-H).
This checkpoint belongs to the R22-I publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-I native external pinned package loader and external consumer lab verified |
| Verified | 196 SHA-256 oracle checks, 6,335 one-bit-per-byte tamper rejections, ten re-pinned bad metadata rejections, 8 sizes/7 path cases, private RX snapshot and forced mprotect EPERM cleanup, 36 external transfers, 28 invalid framing/5 invalid CLI/17 package negatives; frozen regression and exact byte regeneration |
| Benchmarks | 270 matched pairs/540 launches, 30 live memory observations. 3,422-byte external ELF plus 6,335-byte catalog (9,757 total vs 7,999 embedded). External wins 4/18 wall and 2/18 CPU medians; no universal speed/total size win |
| Evidence | [Report](research/R22-I.md), [tests](r22i/run/tests.txt), [launch summary](r22i/run/launch-summary.csv), [hashes](r22i/SHA256SUMS) |
| Dependencies | Linux x86-64 4 KiB page, frozen R22-H package and resolver, 965-byte scalar SHA-256, 1,736-byte loader, anonymous snapshot RX + shared SDK page. No mapped user-space shared libraries or crypto library |
| Limitations | Exact hardcoded package pin not signature/publisher trust; no general loader, path confinement, update rollback or process isolation. File I/O may block; pathname socket negative and AF_ALG probe blocked. Prior peer, physical, durability and profiling gates open |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-J independent second consumer and native package lifecycle: version allowlist, validated staging, atomic activation and rollback, tamper/downgrade/interruption tests |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
