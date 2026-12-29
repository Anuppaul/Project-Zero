# R29-H — Continuity-preserving native keyring update

R29-G made it possible to rekey a signed release state without switching
profiles. R29-H adds the opt-in native `keyring-update-safe` selector on
`dbes-transition-safe`, which refuses a routine root-signed keyring update
that would invalidate the currently committed state's signer.

Use the inherited private parent FD3 and external anchor FD4, with an exact
496-byte request on stdin followed by EOF: the 304-byte root-signed
PZDBKR03 candidate keyring and 192-byte root-signed PZDBAN02 anchor binding
that candidate and the exact current state (or absent-state encoding).
Both private nonblocking cooperative directory leases, the effective anchor,
root signatures, canonical slot records, monotonic keyring and anchor
sequence rules are unchanged.

Before any pending cleanup or writes, the new native guard:
- If a committed state exists, independently authenticates its release
  signature under the old keyring; requires the same signing key identifier
  to remain ACTIVE in the candidate. Inherited monotonic checking ensures
  that identifier's public key cannot be replaced, even if its slot moves.
- If the state is active, verifies its exact installed current release.
  An inactive signed state still requires a valid retained signer.
- If no state exists, requires at least one ACTIVE candidate signer.

The inherited synced keyring/anchor transaction then runs. Exit 0 returns
the exact 304-byte keyring acknowledgment. Exit 1 indicates refusal or an
I/O failure. Validation refusals do not clean pending artifacts. A postcommit
I/O failure requires inspecting `snapshot`; use `recover-anchor` with the
exact signed effective anchor when appropriate. Do not replay an already
committed update. The keyring-only transaction does not alter the state or
installed profile trees.

Recommended rotation sequence: safe add a new active key → `rekey-state`
→ verify `snapshot` → safe revoke the former signer. The existing
`keyring-update` selector is deliberately unchanged for emergency revocation
and remains capable of invalidating a state and failing closed. The new
safe selector does not repair a state whose signer is already revoked,
does not bypass revocation and does not guarantee that unrelated hostile
processes cannot alter the private directories. Policy selection remains
the caller's responsibility.

## Direct machine-code provenance

The original R29-G binary is unchanged. A 388-byte direct-byte extension in
unused first-page RX padding redirects three exact pinned branch sites and
reuses the frozen signed keyring transaction. ELF headers and dynamic
tables are unchanged, all 15 prior commands remain, the file remains
69,808 bytes and no native dependencies are added. NX stack, no W+X.
No compiler or assembler is used; Python only lays out the literal bytes
and drives external verification.

## Cloud verification

```sh
./r29h/verify.sh
```

Requires Linux x86-64, libsodium.so.23, Python cryptography for public lab
test signing, process-local seccomp filter admission and frozen RC1/RC2
archives/deployers. 108 inherited R29-E/F/G test groups replay against the
new executable plus 40 new groups. Native RC1/RC2 deployment, key-slot
reordering, safe rekey/revoke, active and inactive signer protection,
tampering, pending preservation, real keyring/anchor rename EIO and lost
acknowledgment recovery are tested. The unchanged legacy emergency path
is explicitly tested for fail-closed behavior.

This is cooperative public-lab execution, not hostile same-UID protection,
production trust, independent review or physical power-loss qualification.
The historical R29-D 683-group suite is not newly replayed.

[Evidence](observation.json) · [Frozen inputs](SOURCE-SHA256SUMS)
