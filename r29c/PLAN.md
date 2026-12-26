# R29-C frozen acceptance plan

Parent R29-B is lab verified (403 checks) and preserved unchanged with frozen
RC1/RC2 distributions, R29-A/R29-B managers and exact Core admission. Gap:
R29-B authenticates a local root-signed keyring and release-key state only
inside one private parent. Rolling the entire parent back together with its
keyring restores old release keys, revocations and state without detection and
revocation freshness has no external witness.

Implement a bounded successor native manager for the exact frozen RC1/RC2
releases that requires a second caller-owned private anchor directory on FD4
and maintains a root-signed monotonic anchor record there. The anchor binds the
managed parent, anchor directory, keyring generation and exact keyring record
hash. A standalone keyring or anchor rollback fails closed; only rollback of
both directories together remains undetectable and is explicitly not claimed.
Compiled code remains literal x86-64 bytes with external Python layout, ELF
metadata, fixups, anchors and tests only. Reuse exact frozen tree verification,
sealed Core admission and atomic transition policy.

Trusted anchor and keyring domain:
- Embed the same public laboratory root Ed25519 key only; no private root or
  release key, raw seed or production credential is stored in the repository or
  native artifact. External Python oracles derive publicly reproducible
  laboratory test identities.
- The manager requires FD3 managed parent and FD4 anchor directory, rejects
  equal parent/anchor identity, locks both directories exclusively, closes all
  inherited descriptors at or above 5, retains only FD3/FD4 caller descriptors
  and stdio, and opens its own private duplicate descriptors for the locked
  directories.
- A fixed 304-byte root-signed keyring `PZDBKR02` has a 240-byte body (magic,
  positive u64 generation, managed parent device/inode, anchor device/inode,
  four fixed 48-byte slots: u64 id, u64 status 0 empty / 1 active / 2 revoked,
  32-byte public key) and a 64-byte root signature. Parent identity, anchor
  identity, slot encoding, uniqueness and at least one nonempty slot are
  required. Keyring file size/mode/owner/link metadata and root signature are
  authenticated before use.
- A fixed 152-byte root-signed anchor `PZDBAN01` has an 88-byte body (magic,
  positive u64 sequence, managed parent device/inode, anchor device/inode,
  keyring generation, 32-byte SHA-256 of the full 304-byte keyring record) and
  a 64-byte root signature. Anchor file size/mode/owner/link metadata and root
  signature are authenticated before use and must match the current keyring
  generation and exact keyring SHA-256.
- State record `PZDBAC05` is 216 bytes: unchanged 152-byte body fields (magic,
  positive u64 generation, u64 release key id, canonical current/previous
  profile slots and parent identity) plus a 64-byte Ed25519 signature from the
  active release key selected by the authenticated keyring. A state signed by
  a revoked, unknown or inactive key fails closed. Failed operations leave
  committed state/keyring/anchor bytes unchanged and emit no stdout.

Commands, trusted bootstrap and keyring freshness:
- Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
  `core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
  `keyring-bootstrap`, `keyring-update`, `anchor-status`.
- Fresh state requires no committed keyring, state or anchor. Orphan keyring,
  state or anchor combinations fail closed. All state/Core/keyring/anchor
  commands require an authenticated keyring matched by its effective anchor.
- `keyring-bootstrap` requires no existing keyring, state or anchor and reads
  one exact composite request: 304-byte keyring followed by 152-byte anchor
  (456 bytes total). Both are root-signed; the anchor must match the keyring and
  carry a positive sequence. `keyring-update` requires an authenticated existing
  keyring and effective anchor, a strictly higher keyring generation with
  R29-B additive/sticky-revocation semantics, and a strictly higher anchor
  sequence. Old nonempty key ids remain with the same public key; revoked keys
  cannot become active; new keys must be active.
- Keyring bootstrap/update stages private mode-0600 keyring and anchor pending
  records with fsync, commits the keyring atomically by `renameat2` (no-replace
  when absent), then commits the anchor atomically with fsync of both
  directories. Unsafe pending residue is left intact; only authenticated private
  regular single-link mode-0600 residue of at most 304 bytes (keyring) or 152
  bytes (anchor) is removed after request authentication.
- Crash recovery: if a committed keyring is matched by a valid root-signed
  anchor pending record with a higher sequence than the committed anchor,
  read-only commands treat that pending anchor as the effective anchor and
  report it on `anchor-status`. The next mutation finalizes it atomically and
  fsyncs the anchor directory before staging its own records. Rotating or
  revoking keys, including revoking the current state signer or all keys, keeps
  root-signed keyring/anchor authority available while state authority fails
  closed as specified.

Acceptance:
- Deterministic literal-byte ELF and hex; dynamic dependencies exactly
  `libsodium.so.23` plus glibc/loader; no W+X, no executable stack, RELRO.
- Exact RC1/RC2 publish, keyring bootstrap with composite root-signed anchor,
  status, signed activate, upgrade, rollback, deactivate, direct RC2
  activation/deactivation, active Core version/catalog/build/inspect parity,
  keyring update, anchor-status, rotation to keys B/C, revocation, final
  all-revoked keyring with state authority fail-closed and anchor still
  root-authenticated.
- All 456 bytes of keyring bootstrap/update composite requests and all 304
  bytes of committed keyring, all 152 bytes of committed anchor, all 216 bytes
  of v5 state request and committed state mutations fail with no committed
  mutation. Wrong root/release signer, revoked/inactive/unknown key, signed
  semantic negatives, parent/anchor identity mismatch, keyring/anchor binding
  mismatches, sequence monotonicity, metadata faults, pending residue, tree
  mutations, corrupt current/previous/successor and active Core admission under
  Landlock read confinement.
- Parent-only keyring rollback, anchor-only rollback, orphan anchor, missing
  anchor and pending anchor recovery/finalization are explicitly tested.
  Coordinated rollback of both directories remains out of scope and documented.
  The anchor binds the keyring generation and exact keyring record hash, not
  the state generation; rollback of an individually valid state under the
  currently authenticated keyring remains the inherited R29-B limitation.
  External hardware/remote monotonic roots, production key custody and online
  revocation freshness are not claimed.
- Real SIGKILL/probe checkpoints for keyring, anchor and state commits (18
  marks) plus injected keyring/anchor/state file/parent fsync denial; lock
  contention on both directories; unlink/rename denial; independent Python
  root/release oracle; old R28-C/R28-E/R29-A/R29-B domains and managers fail
  closed on the new domain and new manager rejects old domains.
- Preserve exact frozen RC1/RC2, R28-A/B/C/D/E, R29-A and R29-B artifacts and
  replay R29-B and R29-A regression. No C benchmark, production key custody,
  online revocation feed, external hardware monotonic root, coordinated
  two-directory rollback protection or physical/desktop/provider acceptance
  claim.
