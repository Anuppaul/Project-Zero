# R28-AK — Independent native proof-journal handoff

[Candidate and verification](../r28ak/README.md) · [ABI](../r28ak/ABI.md) ·
[Dual-authority tests](../r28ak/tests.txt) · [Private Xorg](../r28ak/xorg.txt) ·
[Installed native author](../r28ak/author.txt).

R28-AJ relied on a caller-established expected proof. This candidate stores
that proof independently, using two distinct explicit directory authorities.
A 232-byte canonical journal binds destination directory identity, basename
and exact PZWRPL01 record. It is linked and synchronized before bundle link;
recovery verifies and synchronizes both without overwriting either. The
native publisher is 27,269 bytes and recovery 7,557 bytes, both literal native
instructions plus frozen SDK services.

| Evidence | Groups |
|---|---:|
| Authority/publication/recovery/fault/race | 42 |
| Actual private Xorg | 4 |
| Installed native author | 10 |
| Total | 56 |

Real link and sync failures/crashes preserve phase-dependent residues.
Concurrent publishers elect exactly one proof+bundle winner. Recovery rejects
an independently valid substituted bundle, copied journal for wrong name or
directory, all single-byte high-bit journal corruptions and actual journal
replacement/content mutation at final directory sync. A standalone journal
is not a backup and never authorizes fabricating missing bundle bytes.
The caller must protect and trust FD5; this is not signed authentication or
same-UID adversary isolation. Frozen artifacts and external acceptance gates
remain unchanged. Next candidate: explicit guarded inventory/classification
of journal-only, bundle-only and paired states without deleting evidence.
