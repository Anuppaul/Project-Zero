# R28-AY — Independent native resync outcome verification

Bounded cloud candidate, direct machine-code native Linux x86-64.
[Implementation](../r28ay/README.md) · [ABI](../r28ay/ABI.md) ·
[Native results](../r28ay/tests.txt) · [Xorg](../r28ay/xorg.txt) ·
[Author](../r28ay/author.txt) · [Replay](../r28ay/verify.txt).

The 5,381-byte verifier independently validates the 336-byte
PZRSOUT1 record, semantic phase grammar, exact expected context,
three held directory identities and caller-observed raw resync wait
status. Valid non-success is reported as such, without promotion.
18 native groups, four actual private Xorg groups and six installed
native author groups. Exhaustive bounded counter cross-product,
individual byte flips and truncations; actual sync faults and actual
post-receipt SIGKILL. No target reads or changes.

Unkeyed digest and caller-supplied observations do not authenticate
provenance. No physical owner, hosted acceptance, production or
durability claims. Frozen 2,993 external acceptance baseline preserved.
Next R28-AZ: integrated sealed native resync-outcome supervision,
actual owned-child wait and bounded verification.
