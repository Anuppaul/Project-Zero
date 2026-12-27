# R28-BS — Authorized candidate OSV screening

Status: actual completed scoped candidate scan; dependency gate remains BLOCKED.


Explicit owner approval was obtained for the exact 29 public candidate PyPI package names and versions. The actual request was compared to BR closure and independently read from the private candidate venv; only MCP 1.29.0 → 1.30.0 and PyJWT 2.13.0 → 2.15.0 differ from BQ. Actual HTTPS OSV querybatch returned HTTP 200 and 29 empty results, with no continuation token. Exact request/response bytes retained; capture timestamp is an observation, not authenticated historical evidence. No private data, certificate contents or paths were sent.

| Metric | Original BQ capture | Updated BS capture |
| --- | ---: | ---: |
| Exact packages | 29 | 29 |
| Returned advisory references | 34 | 0 |
| Packages with returned references | 2 | 0 |

These are two point-in-time database captures of different versions, not proof that every vulnerability is fixed. The original 20 alias groups and one group without a fixed event remain historically recorded. BS-A historical reconciliation and BS-B local behavioral matrix provide orthogonal evidence. No returned candidate advisory details required retrieval. The candidate is not deployed into the managed environment. Reachability, all upstream vulnerabilities, managed CA authorization, origin policy and physical/production acceptance are not certified.

Offline parser enforces exact candidate scope and ordering, complete response cardinality, no continuation token, valid unique reference shape, exact captured hashes and observed HTTP 200; any nonempty result requires a separate detail review and is refused by the clean-capture verifier, not silently accepted. Eight evidence groups. No native runtime or frozen release changes. Overall dependency gate remains BLOCKED; strict exits 3.

Next: owner-controlled isolated candidate deployment/qualification contract, without changing managed packages or CA trust configuration; production acceptance remains independent.

See [capture](../r28bs/capture.json), [observation](../r28bs/observation.json) and [owner boundary](../r28bs/OWNER.md).
