# External evidence sources and scope

- https://pypi.org/project/certifi/2026.10.19/ — official version,
  artifact filename, SHA-256 and publisher identity metadata previously
  pinned in R28-BM. Exact wheel obtained through ordinary pip download
  with --no-deps --only-binary=:all:, explicit PyPI index and no install.
  136464 bytes, SHA-256
  42d35340cc5b9ba78e818ddbff0c5b1c2b779de448a340fd1b989f5fa8670e1b.
  See [wheel observation](wheel-observation.json).
- https://docs.pypi.org/attestations/consuming-attestations/ — official
  pypi-attestations verify pypi guidance; invoked with exact local wheel
  and repository https://github.com/certifi/python-certifi.
- https://pypi.org/project/pypi-attestations/0.0.32/ — official verifier
  wheel hash ec7bc5919783964a2b4605fc10e2167a2031daa1efbc04bfadc4a653cda480e6.
  Exact tool wheel acquired and checked before scratch-only installation.
  [Tool inventory](attestation-tool-inventory.json) records observed pip
  closure and download hashes. Tool dependency archive digests are not
  independent publisher attestations.
- [Attestation attempt](attestation-observation.json): process exit 1,
  PyPI Integrity API DNS failure before provenance retrieval. No fallback
  trust or TLS bypass, no offline stale-trust substitution.
- [Installed comparison](installed-comparison.json): current cloud host
  only, read-only, package and its dist-info directory inventory. Neither
  exact upstream wheel nor package comparison determines who authorized
  system CA substitution. Unhashed bytecode is not authenticated.
  Independent security/legal review and physical/hosted/production
  acceptance remain separate obligations.

The actual wheel and scratch verifier environment are not included in the
project runtime or redistributed in this repository. The exact public wheel
may be retrieved separately and validated by its pinned hash.
