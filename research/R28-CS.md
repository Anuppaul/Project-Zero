# R28-CS — Reparented native window selection

The owner reported R28-CR failure at summary-launch: multiple matching
windows. A matching title can belong to both a native client and its
window-manager parent frame. Owner topology remains unobserved. The revised
external test requires the exact native WM_PROTOCOLS and WM_NORMAL_HINTS
properties and chooses the deepest qualified client only if every matching
title belongs to the one ancestor chain. Independent or ambiguous matches
are refused. A target rerun reached summary interaction and exposed deferred
pointer motion on XWayland. The pointer reached the requested coordinates
after the X server grab was released. The click guard now waits outside the
grab and rechecks the client, geometry, coordinates, pointer hit and modifier
state under a fresh grab before clicking.

Fresh actual private authenticated Xorg tests pass both native modes in
a normal layout and in a real reparented same-title frame, with unrelated
same-title window rejection before input for each mode. Additional pure
selection cases check nested copied properties, no qualification,
parent-only and unrelated ambiguity. A pointer regression exercises
deferred motion and refusal when coordinates drift before the click.
The Ubuntu 26.04 XWayland target rerun verified exact native origin for
summary and profile. The result is automated evidence with
`physical_witness=false` and `gate_promoted=false`.
Strict production still exit 3.

[Owner command](../r28cs/README.md) · [fresh results](../r28cs/tests.txt)
