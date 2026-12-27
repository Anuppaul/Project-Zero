# R28-BQ — Authorized optional dependency vulnerability screening

Status: actual OSV results; dependency gate BLOCKED.


External evidence only. With explicit owner approval, sent the 29 exact frozen public PyPI package names and versions to OSV's official HTTPS querybatch endpoint. HTTP 200, 29 ordered results, 34 advisory references, no continuation token. Subsequently fetched all 34 public advisory records by their returned IDs. No credentials, paths, certificate material or source code were sent. The exact public query/response bytes and exact UTF-8 advisory bodies (inside a bounded gzip JSON map) are retained. The capture timestamp is filesystem observation, not a signed time assertion.

| Package | Installed version | Returned references | Alias-connected groups | Reported fixed events for matching version ranges |
| --- | --- | ---: | ---: | --- |
| mcp | 1.29.0 | 5 | 5 | 1.30.0 (all five) |
| pyjwt | 2.13.0 | 29 | 15 | 2.14.0 or 2.15.0 (14 groups); one group without a fixed event |
| Other 27 | frozen exact versions | 0 | 0 | Not applicable |
| Total | 29 packages | 34 | 20 | 19 groups with fixed events reported by all references |

The unclosed PyJWT group is GHSA-gvp8-978c-rx2q / PYSEC-2026-4146 (alias CVE-2026-103001; reported last affected 2.13.0, no fixed event). A last-affected boundary is not a verified release fix. Alias deduplication does not merge merely related entries or claim that different IDs cannot describe overlapping problems. All returned details independently list the queried version in a matching PyPI affected branch and consistent ecosystem range; batch microsecond timestamps match detail timestamps truncated to microseconds. No CVSS ranking, reachability/exploitability, installed patch, no-vulnerability guarantee or trusted installation claim. Empty results are only absence of returned advisories in this capture.

The optional MCP root depends on PyJWT >=2.10.1 in the frozen inventory. These are optional external transport/tooling dependencies, not the delivered native DBES runtime. Do not modify managed packages or frozen release artifacts. A separate isolated candidate review must assess compatibility, provenance, revised dependency closure, actual advisory screening with newly authorized candidate versions, and relevant security tests. The unresolved PyJWT group requires upstream clarification or tested mitigation/avoidance; do not mark it resolved because a higher version exists. CA substitution authorization, tag-signature status, physical accessibility/desktop receipt and production gates remain open.

Run `./r28bq/verify.sh --new-only` for eight captured-input and negative test groups. Default includes preceding frozen regression. `--require-external` exits 3 on successful evidence replay. Offline verification is not a fresh network query, authenticated advisory snapshot, or new acceptance. No native runtime change.

See [evidence and verifier](../r28bq/README.md), [capture](../r28bq/capture.json), [owner next steps](../r28bq/OWNER.md).
