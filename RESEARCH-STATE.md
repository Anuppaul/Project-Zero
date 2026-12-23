# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`57040efe7aa4ed80f8e7248e37afbe12b33009f0` (R22-F).
This checkpoint belongs to the R22-F1 publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-F1 paired native session hashing, 6,450-byte selected receiver, lab verified |
| Verified | Original public ABI guards; 16 maximum-size and mixed sessions, malformed/stalled isolation, 4 R22-E client pairs; 11 unequal-length odd-count sessions; 109 guarded pair and 5 scalar-tail helper checks; both candidate wrappers reproducible |
| Benchmarks | 96 five-way groups (480 batches) and 96 six-way groups (576 batches); paired wins all eight wall/CPU median cells vs each comparator; frozen wall reduction 16.90–27.13%; 40 memory and 40 diagnostic observations; unsuccessful unroll/reuse retained |
| Evidence | [Report](research/R22-F1.md), [tests](r22f1/run/pair-tests.txt), [summary](r22f1/run/pair-summary.csv), [hashes](r22f1/SHA256SUMS) |
| Dependencies | Linux x86-64, frozen R22-D2 bootstrap/SDK; no user-space libraries. Private staged engine paired with its wrapper; public R22-F engine unchanged |
| Limitations | Private staging not public API; cooperative same-process isolation, not hostile-code boundary. Receipt in-memory only, not durability; broker trust, foreign UID and abstract listener gates open. No single-session/multicore generalization |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Prior verified | [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-G reusable client-side nonblocking progress and same-process multiplexed client; exact receipt, independent deadlines and backpressure, R22-E/R22-F1 interoperability; matched C/process performance and failure checks |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
