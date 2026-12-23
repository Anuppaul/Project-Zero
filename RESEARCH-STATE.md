# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`0aefc52184b2301b9283b3f63da236f41772914b` (R22-G1).
This checkpoint belongs to the R22-H publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-H strict v1.0 network catalog and independent native integration fixture lab verified |
| Verified | 3 exact frozen components, 5 exports, 815 native rejections, 18 offline integrity negatives, 20 external wire/deadline checks, 36 native exchanges, 28 malformed framing, 5 invalid CLI and 14 corrupt embedded headers; byte-exact regeneration and prior regressions |
| Benchmarks | 270 measured native integration launches, 15 live memory observations; auto repeat 2 1 MiB 4.641 ms median, median RSS/PSS 2,076/2,072 KiB after transfer; no comparable C baseline or speed superiority claim |
| Evidence | [Report](research/R22-H.md), [tests](r22h/run/tests.txt), [catalog](r22h/catalog.json), [launch summary](r22h/run/launch-summary.csv), [hashes](r22h/SHA256SUMS) |
| Dependencies | Linux x86-64 4 KiB page, exact frozen R22-D2/F/G raw bytes, one anonymous runtime RX page; no shared user-space library |
| Limitations | Exact fixed metadata only; native lookup is not payload integrity or signature authentication. No external package loader, remote identity, physical Ubuntu/durability, foreign-UID/abstract listener acceptance or local source/sink deadline. Prior profiling blocked |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-I external native SDK package loading, pinned digest, strict version, bounded IO and immutable RX mapping, independent consumer and negative tamper/version/mapping checks |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
