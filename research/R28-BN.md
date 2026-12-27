# R28-BN — Published wheel and installed-member comparison

Status: partial external-gate progress; dependency-record still BLOCKED.

The actual published certifi 2026.10.19 wheel was obtained via ordinary
PyPI download without installation. Its 136,464 bytes have SHA-256
42d35340cc5b9ba78e818ddbff0c5b1c2b779de448a340fd1b989f5fa8670e1b,
identical to the independently observed published pin. Frozen BM
read-only verifier independently confirms all 11 hashed RECORD members;
the CA content matches the exact upstream source and historical expected
RECORD digest.

New installed comparison observes all 19 RECORD paths and complete
package/dist-info directory inventory:
- 10 of 11 published hashed members match installed content; only the
  known CA symlink differs.
- All 11 installed expected hash/size rows match published wheel values.
- Two installer-generated extras match installed RECORD; five generated
  bytecode extras lack hashes and are not authenticated.
- No unrecorded member observed in these two directories. RECORD itself
  is not a hashed upstream member.

Official pypi-attestations 0.0.32 was independently matched to its
published wheel hash and installed with 28 dependencies only in isolated
scratch. Official verifier with the expected repository and exact local
wheel was attempted, returned 1: PyPI Integrity API DNS failed before
provenance retrieval. No independent publisher-signature verification,
no proof of installation authorization, no trust workaround, no package
or CA modifications and no external gate promoted.

Seven offline test groups; eighth actual published wheel replay passed,
including strict exit 3. Actual wheel not redistributed in repository,
offline mode verifies pinned recorded observations and synthetic
comparison cases, not real wheel bytes. Use explicit --wheel for actual
reproduction. Frozen prior artifacts/runtime unchanged.

See [sources](../r28bn/SOURCES.md), [wheel](../r28bn/wheel-observation.json),
[comparison](../r28bn/installed-comparison.json), [attestation attempt](../r28bn/attestation-observation.json),
[actual verification](../r28bn/verify-wheel.txt), [owner workflow](../r28bn/OWNER.md).
Historical 27 dispositions and 2,993 supported lab baseline unchanged.
Next actionable: authorized independent publisher provenance and
installation authorization, actual physical/hosted/client and production
obligations. No external acceptance inferred.
