# R28-CQ — Real owner-reported empty-number Xauthority compatibility

New owner-side compatibility launcher, not a runtime change. Owner reported
exact target preflight and eight reviewed binaries successfully sealed,
but authorization failed at the strict display-number check. A follow-up
redacted owner diagnostic showed both selected MIT records had empty
display-number suffixes. Actual xauth with two generated private numeric
authority records reproduces that output for :0 and :9; the frozen parser
refuses it. The revised parser accepts already-selected empty-number
records and explicit matching-display records only if all selected MIT
values normalize to one unique cookie. Actual mixed records verified,
distinct matching values refused, other explicit display excluded.
Eleven malformed/unrelated/ambiguous/oversized cases and six malformed
numbers refused; absent DISPLAY preflight still blocked; eight frozen
native images sealed. The original bounded xauth selection, local
filesystem socket, native server authentication, witness and review
protocols remain unchanged. No credential exposure or access policy
change. No target re-run observed yet, no physical evidence or gate
promotion; strict production exit3 and exact prior matrix.

[Corrected owner launcher](../r28cq/README.md) · [fresh verification](../r28cq/verify.txt)
