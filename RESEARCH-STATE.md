# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`674e325f19e6229fe1c623d2fb63ed5be4985108` (R22-Q).
This checkpoint belongs to the R22-R1 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-R1 authenticated cache writer lab verified |
| Verified | 12,464-byte native authenticated cache writer; 4,672 assertions including 1,114 wire mutations, cache restoration, stage substitution, lost ACK, contention and process-kill recovery. 180 matched Q/R1 pairs (720 native launches); added cache durability slower in all four wall/CPU medians. Independent consumer freshness, remote service and physical durability remain open. |
| Benchmarks | 180 matched Q/R1 pairs; repeat 2 advance 2.862 vs 3.147 ms, query 2.133 vs 2.358 ms wall median; feature cost, not equivalent workload |
| Evidence | [R22-R1](research/R22-R1.md) · [Reproduce](r22r/) · [Results](r22r/run/verify.txt) |
| Dependencies | Linux x86-64, glibc loader, libsodium.so.23, openat2, trusted procfs and R22-I SHA-256 |
| Limitations | Public test keys, trusted authority state and FD configuration, cooperative cache directory; no confidentiality/ACL, real independent service, TPM/physical durability or consumer freshness yet |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Supplemental signed activation | [R22-M-ALT](research/R22-M-ALT.md): Independent R22-L-parent alternate, reconciled after canonical M/N. 15,091 exact active-state/status checks, including 2,304 envelope bit flips and 12,670 payload byte mutations through the lifecycle. 90 matched K/ALT pairs, 120 early-exit launches, ten stopped-child memory observations; ALT slower in every matched wall/CPU median. Canonical M/N and next roadmap unchanged. |
| Prior verified | [R22-Q](research/R22-Q.md) authenticated anchor transport; [R22-P](research/R22-P.md) independent lab anchor; [R22-O](research/R22-O.md) signed transition counter; [R22-N](research/R22-N.md) persistent signed envelope; [R22-M](research/R22-M.md) signed activation; [R22-L](research/R22-L.md) signed verifier; [R22-K](research/R22-K.md) confined manager, [R22-J](research/R22-J.md) version-aware lifecycle and two consumers; [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-R2 independent native exchange and ping consumers with fresh authenticated authority query before execution |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
