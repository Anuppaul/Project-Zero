# R28-CS — Reparented native window selection

The owner reported R28-CR failure at summary-launch: multiple matching
windows. A matching title can belong to both a native client and its
window-manager parent frame. Owner topology remains unobserved. The revised
external test requires the exact native WM_PROTOCOLS and WM_NORMAL_HINTS
properties and chooses the deepest qualified client only if every matching
title belongs to the one ancestor chain. Independent or ambiguous matches
are refused. The original pointer hit check and local authorization remain
unchanged. No native binary, acceptance criteria or owner manifest changes.

Fresh actual private authenticated Xorg tests pass both native modes in
a normal layout and in a real reparented same-title frame, with unrelated
same-title window rejection before input for each mode. Additional pure
selection cases check nested copied properties, no qualification,
parent-only and unrelated ambiguity. The actual Ubuntu target rerun is
pending. Automated evidence only, no human witness or gate promotion.
Strict production still exit 3.

[Owner command](../r28cs/README.md) · [fresh results](../r28cs/tests.txt)
