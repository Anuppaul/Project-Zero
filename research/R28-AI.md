# R28-AI — Native durable session bundle publication

[Candidate and verification](../r28ai/README.md) · [ABI](../r28ai/ABI.md) ·
[Tests](../r28ai/tests.txt) · [Private Xorg](../r28ai/xorg.txt) ·
[Installed author](../r28ai/author.txt).

The R28-AH transfer could emit an incomplete prefix. The new independent
candidate changes only the publication sink: a directory authority, anonymous
inode, checked complete writes, file sync, no-replace link, inode and directory
sync. The native inspector independently validates the unchanged bundle
framing, receipt, exact captured CSV and replay proof. Both are authored as
literal native bytes and reproduce via the existing installed author gateway.

| Evidence | Result |
|---|---:|
| Publication/inspection groups | 27 |
| Actual private Xorg groups | 4 |
| Installed native-author groups | 10 |
| Total | 41 |

Actual fault injection distinguishes pre-link failures (no new file) from
post-link uncertainty (complete file retained). Concurrent writers to the same
name have exactly one winner. Independent verification accepts both selectors
at 3,120 rows and rejects 3,121 without publication. Native recovery/resync
for a large complete bundle is the next candidate, not implemented here.
Physical owner workflow, actual power-cut durability, hosted model acceptance,
accessibility and production acceptance remain open. No frozen baseline or
release is changed; C comparisons remain deferred.
