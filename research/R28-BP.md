# R28-BP — CA bundle composition and dependency screening boundary

Status: measured cloud evidence; dependency gate BLOCKED.


External, read-only evidence tooling; no delivered binary/runtime, trust configuration or package changes. The R28-BO wheel publisher evidence remains intact. On the managed cloud host the installed certifi CA symlink resolves to the system bundle, which differs from the pinned publisher-authenticated wheel. Reconstructing from enabled system configuration entries in order and sorted local CA sources (adding a final newline where necessary) produced the exact existing 227,873-byte bundle. 148 enabled plus four local files account for all 152 PEM certificate bodies. The upstream wheel has 120; 110 overlap, 42 system-only and 10 upstream-only. These are aggregate DER-body SHA-256 multiset comparisons, not X.509 validity or trust-policy verification. Neither individual certificate names, hashes nor contents are included. Read-only stable input checks and bounded path/PEM parsing are diagnostic, not an adversarial filesystem isolation boundary.

The 29 frozen optional MCP package versions match the local installed metadata. No vulnerability query was sent: external transmission of exact name/version pairs requires explicit user approval. Findings are unknown, never zero by default. The missing package-manager record does not establish who authorized the CA substitution. Actual delegated installation authorization, tag signature verification, physical receipt, accessibility and production acceptance remain outstanding.

Offline: `./r28bp/verify.sh --new-only`. Actual host replay: `./r28bp/verify.sh --new-only --wheel /path/to/pinned/certifi-wheel.whl`. Omit new-only for predecessor regression. Strict external gate exits 3 even on successful evidence collection. Recorded host evidence is not portable certification.

See [implementation and evidence](../r28bp/README.md), [owner boundaries](../r28bp/OWNER.md), [actual replay](../r28bp/tests-wheel.txt).
