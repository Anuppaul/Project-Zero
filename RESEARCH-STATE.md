# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled verified parent:
`3ed836bc429a3b08fa90c9e0851ea0acad0cb46d` (R21-C2).
This checkpoint belongs to the R22-B publication commit; verify its
commit and file tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 SDK / Phase 3 independent apps; production acceptance not reached |
| Latest milestone | R22-B absolute monotonic network transaction deadline |
| Verified | 136 frozen native wire cases, 33 final deadline cases across three builds, three prior over-budget contrasts, two cross-pair exchanges, 2,048 timed child launches |
| Benchmarks | Both C baselines beaten in 8/8 exchange/end-to-end/child CPU median cells; R22-A weaker-semantics reference wins most CPU and timing cells |
| Evidence | [Report](research/R22-B.md), [deadline](r22b/run/deadline.csv), [run 1](r22b/run/summary.csv), [repeat](r22b/repeat/summary.csv), [hashes](r22b/SHA256SUMS) |
| Dependencies | Static Linux x86-64 syscalls, kernel socket and monotonic clock support; no external user-space library |
| Limitations | One-shot loopback, fixed 1s network budget, local stdin/stdout unbounded, no hard real-time/peer auth/version; new deadline context private |
| Prior verified | [R21-C2](research/R21-C2.md): static versioned storage, four former benchmark losses reversed, 5,760 verified launches; R22-A original wire and 598 direct-call checks preserved |
| Blocked branch | Native storage QEMU power-cut: package TLS failure and no guest tools; [setup](r21c2/README.md). Physical power cut/Ubuntu evidence remains open |
| Next executable task | R22-C: explicit versioned wire envelope and fail-closed version/peer policy, compatibility and negative tests, fair C benchmark, then SDK deadline context integration |
| Open release gates | SDK stable ABI/integration, physical Ubuntu, data durability, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after framework acceptance |

Master goal remains incomplete. Preserve all unsuccessful experiments and
negative benchmark results. Do not bypass power-cut or physical/production
release gates.
