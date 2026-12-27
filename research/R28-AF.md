# R28-AF — native report-semantic verification

Bounded cloud verified, separate v3 candidate. R28-AC remains blocked and all
frozen releases and prior acceptance claims are unchanged.

A v2 receipt with a correct hash and pinned identities can contain arbitrary
report bytes: v2's intentional integrity-only contract was independently
reproduced. The new v3 native publisher/resync/inspector share a literal
bounded grammar parser and per-mode report feasibility checks.

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| receipt-v3 | 25,093 | 93f2cb80d67ef98ff6c675a2e8c6f93b8e648e981d007ea077102d392f3f745b |
| inspect-v3 | 4,293 | c17f4544c19ec1fc234d46fbcb3ac70e379beaeff3327d5a74632b653426e5df |

Canonical JSON only, 0..3120 rows, exact fixed profile arithmetic, summary
endpoint/extrema feasibility including the minimum necessary interior
observations, exact null/nonempty shape, decimal bound, and exact end of
input. The receipt wire shape remains unchanged except distinct magic
PZWRCP03/version 3. No modification to strict-v8, the two existing consumers,
native SHA-256/write components, or frozen v1/v2 artifacts.

| Evidence | Groups |
|---|---:|
| Native semantic, mutation, integrity, resync and sealed admission | 22 |
| Actual private Xorg success/failure | 4 |
| Fresh installed native MCP authoring build/validate/save/duplicate | 10 |
| Total | 36 |

Included in those groups: 116 exact reports from the real consumers (0 and
3120 included), 405 exhaustive scalar summary tuples compared with actual
possible records, 384 independent profile field mutations, 12 valid profile
boundary cases, rehashed grammar mutations/truncation on every byte position
and receipt integrity mutations. Distinct test-only publisher embeds valid
literal native consumers that return zero after writing impossible reports:
both summary and profile candidates refuse to name a receipt before staging.
Actual private Xorg preserves clean mixed-action publication and refuses
terminal export failures. Prior R28-AE chain is replayed by default.

This proves format and feasibility, not correspondence with a real series,
authenticated provenance, a physical witness or production certification.
Natural short returns on an unmodified 21-byte request are still not induced.
The 36 groups are separate candidate evidence; 2,993 prior acceptance groups
and all external dispositions remain unchanged.

[ABI](../r28af/ABI.md) · [README](../r28af/README.md) ·
[Semantic groups](../r28af/tests.txt) · [Xorg](../r28af/xorg.txt) ·
[Author groups](../r28af/author.txt) · [Replay](../r28af/verify.sh).
