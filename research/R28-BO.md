# R28-BO — Exact published-wheel publisher attestation

Status: real external provenance progress; dependency-record remains BLOCKED.

The official PyPI Integrity API provenance was acquired via HTTPS,
10,005 bytes SHA-256
4997ec42b83bd72c5379b4b1aabeb3fa440947e3dbd6a0bd36788bfa836f0ace.
Exact public bytes preserved. Previously verified PyPI wheel SHA-256
42d35340cc5b9ba78e818ddbff0c5b1c2b779de448a340fd1b989f5fa8670e1b.
The official pypi-attestations 0.0.32 CLI succeeded on the local wheel
and supplied provenance (exit 0) with expected repository.

Additional exact local policy through official Sigstore production API
in online mode verifies signed publish predicate/artifact subject,
GitHub Actions OIDC issuer, exact source repository, source commit
662df63d7906df66f1f07c0751a3dfe9da14d914, tag refs/tags/2026.10.19,
release.yml workflow/SAN/config, runner, trigger, invocation and
visibility. All 29 previously recorded tool versions match. No
staging/offline or TLS trust bypass. This is publish attestation, not
independent reproducible-build proof or new cryptographic implementation.

The current upstream annotated tag targets the exact same commit;
GitHub tag signature verification is false (bad_cert). It is a separate
unverified Git signature, not conflated with successful PyPI attestation.

Eight new groups: four offline checks and four real online checks,
including wrong expected commit/tag, wrong subject digest, corrupted
signature and strict exit 3. Current tool dependencies/version inventory
not independently publisher-attested. Actual wheel remains external
input; captured public provenance is retained. No managed package or
CA change. Installation authorization, external target acceptance, legal/
security and production remain open, native DBES runtime unchanged.
Historical 27 dispositions and 2,993 supported lab baseline unchanged.

See [sources](../r28bo/SOURCES.md), [official CLI](../r28bo/official-cli-observation.json),
[exact policy](../r28bo/publisher-observation.json), [tag observation](../r28bo/tag-observation.json),
[online verification](../r28bo/verify-online.txt), [owner workflow](../r28bo/OWNER.md).
Run `./r28bo/verify.sh` (offline recorded evidence and frozen replay);
explicit online wheel + verifier Python reproduces real cryptographic
verification. Next: real authorized managed-installation authorization
and physical/hosted/client and production obligations. No promotion.
