# R29-B frozen acceptance plan

Parent R29-A is lab verified (240 checks) and preserved unchanged with frozen
RC1/RC2 distributions and managers. Gap: R29-A embeds one public release key
with no root trust anchor, keyring lifecycle, rotation or revocation. Implement
a bounded successor native manager for the exact frozen RC1/RC2 releases with a
root-signed keyring, release-key rotation/revocation and trusted bootstrap.
Compiled code remains literal x86-64 bytes with external Python layout, ELF
metadata, fixups and tests only. Reuse exact frozen tree verification, sealed
Core admission and atomic transition policy.

Trusted anchor:
- Embed one public laboratory root Ed25519 key only in the native manager; no
  private root or release key, seed or production credential is stored in the
  repository or native artifact.
- A fixed 288-byte root-signed keyring `PZDBKR01` has a 224-byte body (magic,
  positive u64 generation, parent device/inode, four fixed 48-byte key slots:
  u64 id, u64 status 0 empty / 1 active / 2 revoked, 32-byte public key) and a
  64-byte root signature. Parent binding, slot encoding, nonzero ids/public
  keys, uniqueness and at least one nonempty slot are required. Keyring file
  size/mode/owner/link metadata and root signature are authenticated before
  use. Roots are public laboratory test identities only.

Trusted bootstrap and key lifecycle:
- Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
  `core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
  `keyring-bootstrap`, `keyring-update`.
- `keyring-bootstrap` installs a root-signed keyring only into a parent with
  no existing keyring and no state, atomically with fsync, rename and parent
  fsync; `keyring-update` requires an authenticated existing keyring and a
  strictly higher generation. Old nonempty key ids remain present with the
  same public key; revoked keys cannot become active; new keys must be active.
  Unsafe pending keyring residue is left intact; only authenticated private
  regular single-link mode-0600 residue of at most 288 bytes is removed.
- State record `PZDBAC04` is 216 bytes: 152-byte body (magic, positive u64
  generation, u64 release key id, canonical current/previous profile slots and
  parent identity) plus a 64-byte Ed25519 signature from the active release key
  selected by the authenticated keyring. A state signed by a revoked, unknown
  or inactive key fails closed. Failed operations leave state/keyring bytes
  unchanged and emit no stdout.
- Rotation is additive while old keys remain active; a transition signed by a
  newly active key replaces state. Revocation makes state/requests signed by
  that key fail closed. Legacy R29-A 208-byte v3 states, signed old-magic
  records, legacy 120/176-byte HMAC states and old managers fail closed across
  domains; no in-place legacy migration is claimed.

Acceptance:
- Deterministic literal-byte ELF and hex; dynamic dependencies exactly
  `libsodium.so.23` plus glibc/loader; no W+X, no executable stack, RELRO.
- Exact RC1/RC2 publish, keyring bootstrap, status, signed activate, upgrade,
  rollback, deactivate, direct RC2 activation/deactivation, active Core
  version/catalog/build/inspect parity, keyring update, rotation to a second
  key, rejection after revocation, and final fail-closed all-revoked behavior.
- Every keyring and state request/state byte mutation, wrong root/release
  signer, revoked/inactive/unknown key, signed semantic negatives, parent
  identity, keyring monotonicity violations, metadata faults, pending residue,
  tree mutations, corrupt current/previous/successor and active Core admission
  under Landlock read confinement.
- Real SIGKILL/probe checkpoints, lock contention and injected fsync/rename/
  unlink denial preserve exact keyring/state/pending outcomes; independent
  Python root/release Ed25519 oracle; old managers fail closed on v4 state.
- Preserve exact frozen RC1/RC2, R28-A/B/C/D/E and R29-A artifacts and replay
  R29-A regression. No C benchmark, production key custody, external monotonic
  anchor, hostile namespace or physical/desktop/provider acceptance claim.
