# R28-AN — Native operation-lifetime cooperative lease protocol

[Candidate and verification](../r28an/README.md) · [ABI](../r28an/ABI.md) ·
[Lease/fault/crash tests](../r28an/tests.txt) · [Private Xorg](../r28an/xorg.txt) ·
[Installed native author](../r28an/author.txt).

R28-AM observed concurrent changes but did not coordinate cooperating
writers. R28-AN independently opens the two explicit directory authorities,
checks their device/inode and acquires nonblocking inode-scoped advisory
flock. Publisher/recovery hold exclusive locks, inventory holds shared locks
through final report write. No borrowed lock conversion, explicit unlock,
lockfile or prior artifact modification.

| Evidence | Groups |
|---|---:|
| Lease, contention, crash, fault and boundary | 25 |
| Actual private Xorg | 4 |
| Installed native author | 14 |
| Total | 43 |

Real kernel notification barriers paused shared inventory at a scanner
boundary and final stdout write, and exclusive recovery at fsync. SIGKILL
released leases during active producer, inventory and recovery; second
lock acquisition denial left no held first lease. Directory rename kept
inode identity, disjoint domains progressed, overlapping domains refused
without deadlock. Prior row/name limits preserved; no uncooperative-writer
exclusion claim. The original repeated metadata observation remains
necessary. No physical power-cut, hosted AI, accessibility, production
filesystem or release acceptance promotion.

Next candidate: native lease-aware recovery operation planning with
explicit read-only state disposition and guarded retry eligibility,
retaining all evidence and never auto-deleting unresolved records.
