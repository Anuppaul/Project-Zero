# R28-BN — Published wheel and complete installed comparison

Partial external-gate progress, not production acceptance. The exact
public certifi 2026.10.19 wheel was downloaded without installing it.
136,464 bytes and SHA-256 match the independently published PyPI pin.
Frozen BM verifier confirms all 11 hashed wheel RECORD members, including
the 238,856-byte CA file matching the upstream source; RECORD itself is
unhashed by design.

New read-only comparison checks the 19 installed RECORD paths against
the exact package/dist-info directory inventory and published wheel.
Ten of eleven upstream hashed members are byte-identical; the sole
mismatch is the known CA symlink. All 11 installed expected hash/size
rows still match the published wheel. Two installer-generated extra
hashed members match their installed RECORD; five bytecode extras are
unhashed and not authenticated. No unrecorded member was observed in
these two trees. RECORD itself is installation-specific.

An official pypi-attestations 0.0.32 wheel was hash-checked against its
published hash and installed with its dependencies only in a separate
scratch venv. The official verifier was invoked on the actual local
wheel with the expected publisher repository; the PyPI Integrity API
DNS lookup failed before provenance retrieval. No cryptographic publisher
attestation was verified. The tool inventory records observed pip archive
digests, not independent dependency attestations.

Seven offline groups cover comparison grammar and recorded evidence.
An eighth group freshly replays the actual acquired wheel and installed
comparison. Tests use private temporary synthetic directories where
specified; no managed package or system trust settings are changed.
Actual wheel is external evidence, not redistributed in the repository.

`./r28bn/verify.sh --new-only` replays offline tests and pinned recorded
reports (not the wheel). Supply `--wheel /path/to/certifi-2026.10.19-py3-none-any.whl`
for the actual eighth group. Omit --new-only to replay the frozen prior
chain. Strict `--require-external` intentionally exits 3. See [OWNER](OWNER.md)
and [SOURCES](SOURCES.md).
