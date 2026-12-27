# R28-BK — Independently signed candidate review ledger

Status: bounded cloud qualification, not external acceptance.

R28-BJ admits only structurally consistent candidates, not authenticated
physical witnesses. BK adds separate external review tooling with an
explicit out-of-band owner fingerprint, owner-signed scoped policy,
distinct reviewer Ed25519 key, canonical domain-separated signatures
over exact challenge and manifest hashes and a contiguous sequence and
hash chain. Portable and original native verification remain distinct.

The owner retains and advances an independent signed checkpoint exactly
one record at a time. Current checkpoint mismatch, replay, tampered
signature or record, and malformed candidate all fail closed. The paired
stale checkpoint and truncated ledger counterexample is explicitly tested;
latest checkpoint custody is an essential external dependency. There is
no human identity proof, independent real-world key custody or physical
event uniqueness proof. No acceptance flag can be signed as true.

Nine test groups in [tests](../r28bk/tests.txt) use lab-only ephemeral
Ed25519 keys and the actual private Xorg BJ GUI fixture, not a real
witness. Includes both native-origin and portable review records and
explicit negative decision, replay, malformed candidates, mutation,
rollback, signature domain, lock and strict gate verification.
SHA-256 manifests pin all prior source inputs and milestone files.
The frozen native product runtime does not gain Python or OpenSSL; these
are external acceptance tooling dependencies only.

Run `./r28bk/verify.sh` or `./r28bk/verify.sh --new-only`.
Strict `--require-external` intentionally exits 3.
See [contract](../r28bk/CONTRACT.md), [owner workflow](../r28bk/OWNER.md),
[verification](../r28bk/verify.txt).

Next: consolidate independently auditable external gate readiness and
remaining physical/hosted/production obligations without manufacturing
acceptance evidence. Real owner and independent reviewer trust, physical
session and accessibility certification remain pending.
