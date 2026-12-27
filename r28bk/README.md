# R28-BK — Independently signed candidate review ledger

External offline review tooling only; frozen native ELF runtime unchanged.
Owner explicitly pins an Ed25519 public key fingerprint, signs a scoped
policy authorizing a distinct reviewer key, and retains the latest signed
checkpoint independently of the ledger. Reviewer signs the precise R28-BJ
challenge and packet manifest hashes, verification mode, decision, previous
record hash and sequence. A reviewer decision is not an acceptance certificate.

Each append requires an exact current checkpoint and creates one exclusive
record with file and directory fsync. The owner then signs one next checkpoint;
until that occurs verification and subsequent appends fail closed. Signatures
use installed OpenSSL, sealed memfd inputs and private files. No credentials
or actual owner/reviewer key material are included in this milestone.

Nine test groups include both actual private Xorg modes through the frozen
BJ fixture, native-origin and portable content verification, replay,
tampering, stale checkpoint, wrong keys and strict gate refusal. Tests
use ephemeral keys and synthetic lab assertions only. A stale checkpoint
substituted together with its prefix is indistinguishable from an earlier
valid state; externally retaining the latest checkpoint is essential.

See [CONTRACT](CONTRACT.md) and [OWNER](OWNER.md).
Run `./r28bk/verify.sh`; use `--new-only` for the new bounded cases only.
`--require-external` exits 3 even after passing laboratory verification.
