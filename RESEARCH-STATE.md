# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`b2a336b0f1b73a37cbd4e460b9419e0527cc1547` (R22-K).
This checkpoint belongs to the R22-L publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-L signed release verifier lab verified |
| Verified | 4,272-byte native ELF and 1,326-byte callable verifier. Both test releases passed. All 2,304 message/signature bit flips and 12,670 payload changes were rejected. Public test key only. Uses installed libsodium. Lifecycle integration remains open. |
| Benchmarks | Repeat 2 median 99.527 microseconds in process, 1564.914 microseconds for full launch |
| Evidence | [R22-L signed release manifests](research/R22-L.md) · [Reproduce](r22l/) · [Results](r22l/results.txt) |
| Dependencies | Linux x86-64, glibc loader and libsodium.so.23, R22-I SHA-256 |
| Limitations | Reproducible test keys, two frozen releases, no activation binding, rotation or persistent rollback protection |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-K](research/R22-K.md) confined manager, [R22-J](research/R22-J.md) version-aware lifecycle and two consumers; [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-M bind signed verification to confined activation using the same immutable snapshot, test replacement and interruption |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
