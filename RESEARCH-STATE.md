# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`d76efa46357db696203bb531000172eecedf8738` (R22-R1).
This checkpoint belongs to the R22-R2 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-R2 independent authenticated native consumers lab verified |
| Verified | Two 12,464-byte native consumers independently authenticate fresh authority queries and compare exact read-only private cache snapshots before RX execution. 17,418 assertions; 1,922 cache and 1,114 wire mutations rejected by both. 180 matched P/R2 pairs (540 native launches); all matched wall/CPU medians slower. No continuous revocation, production credentials, remote service or physical validation. |
| Benchmarks | 180 matched P/R2 pairs; repeat 2 exchange 3 B 1.447 vs 2.614 ms, 64 KiB 8.169 vs 9.537 ms, ping 1.880 vs 2.896 ms wall median |
| Evidence | [R22-R2](research/R22-R2.md) · [Reproduce](r22r2/) · [Results](r22r2/run/verify.txt) |
| Dependencies | Linux x86-64, glibc loader, libsodium.so.23, openat2, trusted procfs and R22-I SHA-256 |
| Limitations | Public test keys, cooperative private roots and trusted authority/FD provisioning, query is observation not continuous revocation; no confidentiality/ACL, independent service, TPM/physical durability |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Supplemental signed activation | [R22-M-ALT](research/R22-M-ALT.md): Independent R22-L-parent alternate, reconciled after canonical M/N. 15,091 exact active-state/status checks, including 2,304 envelope bit flips and 12,670 payload byte mutations through the lifecycle. 90 matched K/ALT pairs, 120 early-exit launches, ten stopped-child memory observations; ALT slower in every matched wall/CPU median. Canonical M/N and next roadmap unchanged. |
| Prior verified | [R22-R1](research/R22-R1.md) authenticated cache writer; [R22-Q](research/R22-Q.md) authenticated anchor transport; [R22-P](research/R22-P.md) independent lab anchor; [R22-O](research/R22-O.md) signed transition counter; [R22-N](research/R22-N.md) persistent signed envelope; [R22-M](research/R22-M.md) signed activation; [R22-L](research/R22-L.md) signed verifier; [R22-K](research/R22-K.md) confined manager, [R22-J](research/R22-J.md) version-aware lifecycle and two consumers; [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-S1 native authority listener/supervisor with explicit Unix peer UID policy and bounded worker lifecycle |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
