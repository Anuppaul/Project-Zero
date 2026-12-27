# R28-AS — Sealed native recovery supervision

[Candidate](../r28as/README.md) · [ABI](../r28as/ABI.md) ·
[Supervision tests](../r28as/tests.txt) · [Actual private Xorg](../r28as/xorg.txt) ·
[Installed native author](../r28as/author.txt) · [Verification](../r28as/verify.txt).

New literal static Linux x86-64 supervisor ELF 18,437 bytes, SHA-256
`fd4ebc53eed45a7ccdfdc38e5948f3e2d53a0bb5f0bbb870a4aef64e710576d9`.
Exact embedded recovery and independent verification images sealed
before start, actual owned-child raw wait4 status, bounded receipt
captured and sealed as verifier stdin, expected verifier status
admitted before reporting. No external raw wait status or executable
path. PZWSUP01 envelope includes exact receipt, exact verifier JSON,
both actual statuses, pinned executable identities and SHA-256 body
commitment. Verified non-success exit 10 distinct from success exit 0.

| Evidence | Groups |
|---|---:|
| Supervision/fault/race/sink | 26 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 36 |

Actual two execveat, three add/get seal pairs, four sync failures,
mutation, child SIGKILL before/after receipt write, verifier SIGKILL,
second fork and receipt seal denial, parent death, deadline, SIGINT/
SIGTERM and closed/full output pipes. Independent byte oracle.
Recovery leases end with exact recovery child; subsequent historical
verification and output are not protected current-state snapshots.
A missing/failed report does not prove no recovery occurred.
No frozen release or 2,993 acceptance baseline changes; physical,
hosted, accessibility, production gates remain open.

Next candidate: R28-AT independent native supervised-envelope admission,
including both embedded identities, raw status pair, inner receipt,
canonical verifier JSON and outer digest, without promoting unkeyed
evidence to authenticated provenance.
