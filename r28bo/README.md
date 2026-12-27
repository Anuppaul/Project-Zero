# R28-BO — Exact published-wheel publisher attestation

Real external provenance progress, not dependency/production acceptance.
The official PyPI Integrity API response was acquired over HTTPS with
normal curl (10,005 bytes), pinned SHA-256 and retained as public evidence.
On the exact independently hash-verified certifi 2026.10.19 wheel,
pypi-attestations 0.0.32 official CLI in isolated scratch succeeded
(exit 0), with the expected publisher repository and supplied provenance.
No offline, staging, insecure TLS or trust-policy bypass.

A separate, stricter external verifier calls the official
pypi-attestations/Sigstore production verifier in online mode with a
fixed local policy: exact GitHub issuer, SAN/workflow, source repository,
tag, source/build/config commit, runner, trigger, run invocation and
visibility, plus exact artifact subject/provenance pins and publish
predicate. It checks the installed verification tool version inventory
recorded in BN. The online API returned a valid verified publish
attestation. This is not a separate cryptographic implementation, a
reproducible build proof, dependency-wide security assessment or proof
of installation authorization.

The current public Git tag target also matches the signed source commit.
GitHub separately reports that tag object's own signature as unverified
(reason bad_cert); we preserve that result, not promote it. The tag
signature is distinct from the verified PyPI publisher attestation.

Four offline recorded-evidence/input groups and four additional real
online groups (positive verification; wrong commit/tag; wrong subject/
signature; strict CLI) exercised the captured public provenance and actual
wheel. Online negatives do not ignore trust connectivity errors.
Exact published wheel remains an external input, not redistributed.
No actual managed CA substitution authorization, no physical, hosted or
production acceptance, no change to native DBES runtime or frozen releases.

`./r28bo/verify.sh --new-only` checks pinned reports and offline tests.
For fresh cryptographic replay supply `--wheel /path/to/wheel
--verifier-python /path/to/isolated/python`; it requires current trust
connectivity and the exact recorded tool versions. Strict exit 3 remains.
See [sources](SOURCES.md), [owner procedure](OWNER.md),
[official CLI observation](official-cli-observation.json),
[exact policy observation](publisher-observation.json).
