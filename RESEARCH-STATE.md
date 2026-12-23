# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`a88fef8fc944992f2f570aa64118531ad6525e71` (R22-I).
This checkpoint belongs to the R22-J publication commit; verify its commit and tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-J version-aware package lifecycle and two consumer ELFs lab verified |
| Verified | 12,668 nonapproved mutations, 1,602 lookup rejects, six SIGKILL checkpoints, two staged revalidation negatives, four injected syscall failures, 60 actual activations and 456 concurrent exact snapshots; native exchange/ping use active package; frozen regression and byte regeneration |
| Benchmarks | 90 native/Python matched pairs, 180 launches, 15 diagnostic memory samples; repeat 2 update 0.427 vs 20.110 ms including interpreter startup on tmpfs; not compiled baseline or physical disk evidence |
| Evidence | [Report](research/R22-J.md), [tests](r22j/run/tests.txt), [summary](r22j/run/summary.csv), [hashes](r22j/SHA256SUMS) |
| Dependencies | Linux x86-64 4 KiB; 2,121-byte two-pin loader, 3,029-byte lifecycle manager, exact SHA/resolver components; directory flock, renameat2, fsync; no native shared libraries |
| Limitations | Exact metadata-only v1.1, two pins not signature trust; trusted cooperative private dir, final nofollow not path confinement; supplied rollback, no automatic backup. Process crash only, tmpfs fsync not physical power-loss evidence. Prior peer/physical/profile gates open |
| Supplemental verified | [R22-C-TCP](research/R22-C-TCP.md): separate strict TCP envelope/address-policy experiment, 2,775 final cases, 33 deadline cases, 2,048 timed launches; no identity/authentication claim. Canonical R22-C and R22-D next unchanged |
| Supplemental client evidence | [R22-G-ALT](research/R22-G-ALT.md): independent alternate from R22-F1, 144 four-way matched groups, 96 matched direct canonical pairs, additional startup and healthy child FD closure measurements; no repeatable alternate win. Canonical R22-G remains frozen baseline. |
| Prior verified | [R22-I](research/R22-I.md) pinned external loader; [R22-H](research/R22-H.md) integrated embedded network catalog; [R22-G1](research/R22-G1.md) private optimized client; [R22-G](research/R22-G.md) frozen public client; [R22-F1](research/R22-F1.md) paired receiver; [R22-F](research/R22-F.md) bounded engine; [R22-E](research/R22-E.md) framed transfer; [R21-C2](research/R21-C2.md) storage; legacy apps retained |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-K native directory-FD confined lifecycle with bounded relative paths, root/file trust checks and path escape/symlink/special file/concurrent replacement negatives |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve unsuccessful experiments and
negative results. Do not bypass power-cut, peer-policy or production gates.
