# R28-AL — Native recovery inventory and state classification

[Candidate and verification](../r28al/README.md) · [ABI](../r28al/ABI.md) ·
[Classification and inventory](../r28al/tests.txt) · [Private Xorg](../r28al/xorg.txt) ·
[Installed native author](../r28al/author.txt).

R28-AK can leave an independent proof journal without a bundle. A pair
might also be mismatched or corrupt. This milestone adds read-only tools
for sorted bounded name inventory and independent per-name state
classification, distinguishing absent, invalid and indeterminate from
admitted structures/content. Valid matched pair does not prove durable sync
or authenticity. Neither tool attempts cleanup or recovery.

| Evidence | Groups |
|---|---:|
| Inventory/classification/fault/race | 36 |
| Actual private Xorg | 4 |
| Installed native author | 10 |
| Total | 50 |

Native classifier is 8,133 bytes; inventory-names is 3,717 bytes. Both are
literal native machine-code candidates. Verify exact bundle metrics/proof
independently of journal; journal-only proof fields cannot be fully verified.
Actual read-boundary mutations detected as indeterminate, not absence.
All journal/bundle bytes individually corrupted, inventory cap and unsupported
names rejected, real journal-only Xorg workflows classified. No sync, target
write or removal; pipe output only. Reads may alter atime. Inventory and
classification are separate calls, not a coherent atomic directory snapshot.
Frozen releases unchanged; physical/power-cut, hosted AI, accessibility
and production acceptance remain open. Next candidate: a bounded native
multi-entry report unifying enumeration and per-name classification with
explicit snapshot uncertainty, before any guarded cleanup policy.
