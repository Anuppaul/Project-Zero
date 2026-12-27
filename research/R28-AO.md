# R28-AO — Native lease-aware recovery planning

[Candidate](../r28ao/README.md) · [ABI](../r28ao/ABI.md) ·
[Planning tests](../r28ao/tests.txt) · [Actual private Xorg](../r28ao/xorg.txt) ·
[Installed native author](../r28ao/author.txt) · [Verification replay](../r28ao/verify.txt).

New literal native static ELF: 18,693 bytes, SHA-256
`a1cc5f869e389951f202ab446f8d42f84242cf517d6c9e338a92a085c50d3cdf`.
No compiler/assembler or Python runtime. Candidate embeds the unchanged
sealed scanner/classifier and maintains shared R28-AN leases across
observations and final report write.

| Evidence | Groups |
|---|---:|
| Plan, fault, race and boundary | 14 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 24 |

Only independently matched pairs have retry-resync eligibility and a
canonical SHA-256 token bound to explicit authority identities, the exact
232-byte journal and both metadata records. Independent oracle checks
every token, inode replacement, metadata change, full observed state
matrix and maximum name and row limits. Missing/invalid/mismatched
evidence is preserved. Real private Xorg normal and uncertain-publication
workflows produce read-only plans; no automatic resync or deletion.
No atomic snapshot against uncooperative writers, authenticated intent,
physical durability or production acceptance promotion.

Next: R28-AP native guarded plan-token execution, requiring fresh
exclusive-lease admission of the exact matching intent before any target
sync; never auto-clean unresolved evidence.
