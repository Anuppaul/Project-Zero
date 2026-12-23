# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`3b38f5b8f39e6d4c0c919b54bbb486d54b09db0a` (R22-S3).
This checkpoint belongs to the R22-S4 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-S4 explicit broker identity and control admission verified; listener pending |
| Verified | Two 12,472-byte native supervisors; listener byte-identical to S3, handoff pins kernel broker PID/UID/GID at startup and per message. 799 assertions passed, including 24 different live PID senders at same UID/GID denied with exact state preserved. 180 matched S3/S4 pairs and 40 memory observations; mixed performance. Real listener blocked by EPERM; broker lifetime/PID reuse remains open. |
| Benchmarks | 180 matched S3/S4 pairs; repeat 2 advance 3.164 vs 2.954 ms, query 2.278 vs 2.148 ms; batch CPU 273.095 vs 271.967 ms; 40 memory observations |
| Evidence | [R22-S4](research/R22-S4.md) · [Reproduce](r22s4/) · [Results](r22s4/run/verify.txt) |
| Dependencies | Linux x86-64, glibc loader, libsodium.so.23, openat2, timerfd, trusted procfs and R22-I SHA-256 |
| Limitations | Public test keys, trusted FD broker (lifetime pin pending) and authority storage; distinct live UID processes, real listener and remote administration, exact resource footprint, physical durability, continuous revocation open |
| Supplemental role/resource evidence | [R22-S2-REPLICA](research/R22-S2-REPLICA.md): Independent S1-parent run, reconciled after canonical S2; both executables and hex artifacts have exactly identical Git blob and SHA-256 hashes. 466 separate assertions, 180 matched steady pairs, 30 startup pairs and 60 live memory observations. Contrary steady timing results vs canonical, mixed startup; no speed win. Canonical S2 and R22-S3 next unchanged. Repeat 2 startup-to-first query 2.064/2.436 ms, idle parent VmRSS median 778/776 KiB, unchanged installed dependency files 2,596,384 B. |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Supplemental signed activation | [R22-M-ALT](research/R22-M-ALT.md): Independent R22-L-parent alternate, reconciled after canonical M/N. 15,091 exact active-state/status checks, including 2,304 envelope bit flips and 12,670 payload byte mutations through the lifecycle. 90 matched K/ALT pairs, 120 early-exit launches, ten stopped-child memory observations; ALT slower in every matched wall/CPU median. Canonical M/N and next roadmap unchanged. |
| Prior verified | [R22-S3](research/R22-S3.md) absolute deadlines and parent death; [R22-S2](research/R22-S2.md) independent UID roles; [R22-S1](research/R22-S1.md) native authority supervisor; [R22-R2](research/R22-R2.md) independent authenticated consumers; [R22-R1](research/R22-R1.md) authenticated cache writer; [R22-Q](research/R22-Q.md) authenticated anchor transport; [R22-P](research/R22-P.md) independent lab anchor; [R22-O](research/R22-O.md) signed transition counter; [R22-N](research/R22-N.md) persistent signed envelope; [R22-M](research/R22-M.md) signed activation; [R22-L](research/R22-L.md) signed verifier; [R22-K](research/R22-K.md) confined manager, [R22-J](research/R22-J.md) version-aware lifecycle and two consumers; [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open; R22-S1 listener acceptance blocked by AF_UNIX SOCK_STREAM creation EPERM ([evidence](r22s1/run/listener-blocked.txt)). |
| Next executable task | R22-S5 lifetime-bound broker process handle and admission revocation; keep listener pending |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
