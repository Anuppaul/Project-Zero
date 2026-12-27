# R28-BM — Upstream dependency source review

Status: partial external-gate progress; dependency-record still BLOCKED.

The R28-AC historical installed mismatch is independently characterized
against the exact upstream release source. PyPI release metadata names
certifi 2026.10.19 and the wheel's published SHA-256, plus publisher
provenance at commit 662df63d7906df66f1f07c0751a3dfe9da14d914.
The exact CA source at that commit was retrieved through the GitHub
connector, 238,856 bytes, SHA-256
50f79f98dac192b20dbf73f35c56f0b0c557ab267ff5199d1117cc1180b70785.
Both independently match installed RECORD's expected values.

The installed managed symlink still resolves to the system bundle:
227,873 bytes, SHA-256
b67dce2c84359d6ba0b0ffbb980c819737cb6fc94aa85ead330ae1e957c69e69.
No attribution, authorization or compromise inference is made.

New external read-only wheel verifier binds the exact PyPI-published
wheel hash, archive shape, bounds, file types, metadata, complete
RECORD coverage and per-member digests and sizes, and exact CA bytes.
No extraction, installation or environmental modification. Wheel
binary was not acquired; its archive grammar was tested with synthetic
fixtures only, including verification against the pinned hash refusal.
No independent publisher-attestation verification.

Seven new [test groups](../r28bm/tests.txt), real source observation
and real local installed observation; strict gate exit 3. Source
replay with retrieved upstream bytes passed. No new external acceptance
pass, no change to prior 27 dispositions, 2,993 supported lab baseline,
frozen releases or native product runtime.

See [sources](../r28bm/SOURCES.md), [source report](../r28bm/source-observation.json),
[installed report](../r28bm/installed-observation.json), [owner procedure](../r28bm/OWNER.md)
and [verification](../r28bm/verify.txt). Run `./r28bm/verify.sh`.
Next actionable: independent exact wheel acquisition without modifying
managed packages, authorization review, and actual physical/hosted/client
and production gates. No automatic promotion.
