# Project Zero research checkpoint

Master authority: [GOAL.md](GOAL.md). Last reconciled parent:
`e273d69ada2580ee64a602d9519034b813fad130` (R21-C; R22-A retained).
This checkpoint belongs to the R21-C2 publication commit; verify its
commit and file tree against main before advancing.

| Field | State |
|---|---|
| Current phase | Phase 2 native SDK and Phase 3 independent application experiments; production acceptance not reached |
| Latest milestone | R21-C2 static versioned storage |
| Verified | Five 1,834-byte standalone ELFs; 5,760 checked launches, all four previously losing cells beat both C variants in both runs |
| Limitations | Bounded R21-C format; SSE4.2; no VM/electrical power-cut claim; static C wall losses retained |
| Evidence | [Report](research/R21-C2.md), [tests](r21c2/run/tests.txt), [run 1](r21c2/run/summary.csv), [repeat](r21c2/repeat/summary.csv), [hashes](r21c2/SHA256SUMS) |
| Blocked branch | QEMU power-cut testing: package TLS failure, no hypervisor/guest tools; [setup](r21c2/README.md) |
| Prior networking | R22-A loopback TCP; total deadline and versioned trust protocol still open |
| Next executable task | R22-B: implement monotonic absolute transaction deadline including fragmented and stalled network requests, benchmark same optimized C, regression test and publish |
| Open release gates | SDK integration/ABI, physical Ubuntu and power-loss evidence, AI integration, packaging, isolation, security, signing, accessibility, production acceptance |
| Long-term | Original binary-first OS only after complete framework acceptance |

Neither the master goal nor the production framework is complete.
Retain all failed experiments, paused research and negative timings.
