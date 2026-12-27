# R28-BM — Upstream dependency evidence (partial external gate)

This is a real new upstream-source comparison, not another synthetic
external acceptance claim. On the current cloud host the existing certifi
2026.10.19 discrepancy remains: the installed CA bundle is a symlink resolving
to the same inode and bytes as the system CA bundle, not the bytes specified
by its installed RECORD.

PyPI lists the release wheel, SHA-256 and publisher provenance for the
release's GitHub commit (see [SOURCES](SOURCES.md)). The source CA file
was independently fetched at that exact commit via the GitHub connector.
Its 238,856 bytes and SHA-256 match the installed RECORD's expected value
exactly. The installed 227,873 bytes reproduce the old discrepancy. This
does not verify who authorized the managed environment's symlink or
independently verify a published wheel or publisher attestation.

A read-only external wheel verifier now checks the published SHA-256
before opening ZIP contents, bounded safe member names/types/size,
metadata, complete RECORD coverage and each non-self hash and size,
including exact upstream CA content. It never extracts or installs a
wheel. The wheel itself was not accessible in this cloud workspace;
the verifier's hostile archive grammar tests use synthetic fixtures only.

Seven test groups pass, strict exit 3, no gate promoted, no modification
of managed package or trust settings, no change to native product runtime.
The 2,993 historical supported lab baseline and 27 historical gate
dispositions remain unchanged. See [owner workflow](OWNER.md).

Run `./r28bm/verify.sh --new-only`; omit --new-only for prior full chain.
The current-host installed snapshot is intentionally environment-specific.
Use `--source-file /path/to/cacert.pem` to independently replay the
source observation against retrieved bytes; tests without it only check
the recorded snapshot and current installed bytes.
