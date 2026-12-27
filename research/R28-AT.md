# R28-AT — Independent native supervised envelope verification

[Candidate](../r28at/README.md) · [ABI](../r28at/ABI.md) ·
[Native tests](../r28at/tests.txt) · [Actual private Xorg](../r28at/xorg.txt) ·
[Installed native author](../r28at/author.txt) · [Verification](../r28at/verify.txt).

New 4,741-byte static Linux x86-64 ELF, SHA-256
`9c864e1905b86592109af08019ffbb1734348428ee5004dbb60bbdafb0165122`.
Literal bytes, no compiler or assembler. Independent admission of
supervised PZWSUP01 envelope, complete framing and digest, both
pinned executable identities, inner receipt phase grammar and digest,
raw child status relationship and exact canonical verification JSON.
Explicit expected basename, token and held directory identities;
caller-observed raw supervisor status must match. No child execution
or target file access.

| Evidence | Groups |
|---|---:|
| Independent verification/fault/race | 24 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 34 |

All 619 single-byte baseline corruptions and 619 truncations refused.
64 pinned-ID, 208 inner-receipt and 283 JSON byte modifications
rehashed externally and refused. Exhaustive 500 uncertain phase
tuples; nine valid. Actual full envelope followed by SIGKILL before
supervisor exit refused. Verified actual supported non-success
statuses return 10, not success. Strict canonical JSON comparison
refuses reordering, alternate representation and duplicates.

No authenticated provenance, proof of caller status origin, present
target state, durable log or physical certification. Frozen releases
and 2,993 acceptance baseline unchanged; physical, hosted,
accessibility and production gates still open.

Next candidate: R28-AU native durable no-replace publication of
independently admitted supervised envelopes under explicit output
authority, with sync and uncertainty evidence, without automatic
cleanup or provenance promotion.
