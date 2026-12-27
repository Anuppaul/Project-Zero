# R28-AP — Native guarded plan-token recovery

[Candidate](../r28ap/README.md) · [ABI](../r28ap/ABI.md) ·
[Guarded execution tests](../r28ap/tests.txt) · [Actual private Xorg](../r28ap/xorg.txt) ·
[Installed native author](../r28ap/author.txt) · [Verification](../r28ap/verify.txt).

New literal x86-64 static ELF 8,709 bytes; SHA-256
`c38d49e5ed725b4ff68c48e06fd5a8f54b245ba090c3560476cf10aa635d53cb`.
Exact approved R28-AO token format, single named pair, fresh exclusive
leases, independent proof and complete bundle validation, exact held
and named metadata, all before any fsync. Four ordered syncs, repeated
journal/metadata verification after each and full held-bundle reread.
No compiler/assembler, subprocess, interpreter, namespace changes or
automatic recovery of unresolved evidence.

| Evidence | Groups |
|---|---:|
| Guarded admission/fault/race/boundary | 21 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 31 |

Independent planner token and native execution agree; malformed, stale and
mismatched cases are refused before sync, including fatal fsync-denial
probes. Kernel notification shows journal, authority directory, bundle
and bundle directory fsync order. Real mutation checkpoints at every
stage stop further syncs with uncertainty. Same-byte replacement and
metadata-only changes invalidate prior observations. Actual Xorg
normal/uncertain publications in both selectors pass guarded resync.
No modification of prior releases or 2,993 acceptance baseline.

Unkeyed token is repeatable while exact state stays unchanged, not a
signature or one-time authorization. Advisory cooperation only; no
atomicity against same-UID direct writers, nor physical power-loss,
hosted, accessibility or production promotion.

Next candidate: R28-AQ native guarded recovery outcome reporting, with
explicit attempted/completed sync phases and token-bound result, preserving
uncertainty and no automatic cleanup.
