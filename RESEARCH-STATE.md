# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`3ac5006501244e22d760ae988b576f2f81b87600` (R22-J).
This checkpoint belongs to the R22-K publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-K directory-FD confined native package lifecycle lab verified |
| Verified | 12,788 assertions; 12,670 mutation operation-policy rejects, strict paths/modes/type, root/inode replacement, stage negatives, injected syscall fails and byte regeneration |
| Benchmarks | 90 native J/K matched operation pairs, 180 launches, exact active after every launch; update medians slightly slower, no overall speed claim |
| Evidence | [Report](research/R22-K.md), [tests](r22k/run/verify.txt), [summary](r22k/run/summary.csv), [hashes](r22k/SHA256SUMS) |
| Dependencies | Linux x86-64 4 KiB; 2,754-byte loader, 3,894-byte static ELF, openat2, trusted procfs, independent directory flock, renameat2, fsync; no native shared libraries |
| Limitations | Single component only; foreign UID, socket/device and mount fixtures unavailable; trust observed at stat points; cooperative directory, no malicious same-UID writer guarantee; pins not signatures, tmpfs not physical durability |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-J](research/R22-J.md) version-aware lifecycle and two consumers; [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-L signed release manifest verifier with explicit public-key trust policy and independent signature/key/version negative vectors |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
