# R29-D frozen acceptance plan

Parent R29-C is lab verified (545 checks) and preserved unchanged with frozen
RC1/RC2 distributions, R29-A/R29-B/R29-C managers and exact Core admission.
Gap: the R29-C external root-signed anchor binds the keyring generation and
exact keyring record hash but not the release-key state generation or state
record hash. Rolling back the managed parent to an older individually valid
state record under the currently authenticated keyring remains undetected.

Implement a bounded successor native manager for the exact frozen RC1/RC2
releases that extends the existing caller-owned private anchor directory on FD4
so its root-signed monotonic anchor covers both keyring and state freshness.
The anchor binds the managed parent, anchor directory, keyring generation and
exact keyring record hash, plus state generation and exact state record hash.
State transitions require a composite release-signed state plus root-signed
anchor request and advance the anchor sequence together with the state
generation. Keyring bootstrap/update anchors bind the new keyring and the
current state (or absent state). Rolling back only the state, only the keyring,
or only the anchor fails closed; coordinated rollback of both private
directories together remains outside this local trust model and is explicitly
not claimed. Compiled code remains literal x86-64 bytes with external Python
layout, ELF metadata, fixups, anchors and tests only.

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
- A fixed 304-byte root-signed keyring `PZDBKR03` retains the 240-byte body
  (magic, positive u64 generation, managed parent device/inode, anchor
  device/inode, four fixed 48-byte slots: u64 id, u64 status 0 empty / 1 active
  / 2 revoked, 32-byte public key) and 64-byte root signature. Parent identity,
  anchor identity, slot encoding, uniqueness and at least one nonempty slot are
  required. Keyring file size/mode/owner/link metadata and root signature are
  authenticated before use.
- A fixed 192-byte root-signed anchor `PZDBAN02` has a 128-byte body: magic,
  positive u64 sequence, managed parent device/inode, anchor device/inode,
  keyring generation, 32-byte SHA-256 of the full 304-byte keyring record,
  u64 state generation and 32-byte SHA-256 of the full 216-byte state record.
  Zero state generation together with a zero state hash canonically encodes
  absent state; any nonzero state binding must match the current state
  generation and exact state record hash. Anchor file size/mode/owner/link
  metadata and root signature are authenticated before use and must match the
  current keyring and state bindings.
- State record `PZDBAC06` is 216 bytes: 152-byte body (magic, positive u64
  generation, u64 release key id, canonical current/previous profile slots and
  parent identity) plus a 64-byte Ed25519 signature from the active release key
  selected by the authenticated keyring. A state signed by a revoked, unknown
  or inactive key fails closed. Failed operations leave committed
  state/keyring/anchor bytes unchanged and emit no stdout.

Commands, trusted bootstrap and keyring/state freshness:
- Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
  `core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
  `keyring-bootstrap`, `keyring-update`, `anchor-status`.
- Fresh state requires no committed keyring, state or anchor. Orphan keyring,
  state or anchor combinations fail closed. All state/Core/keyring/anchor
  commands require an authenticated keyring matched by its effective anchor.
- `keyring-bootstrap` requires no existing keyring, state or anchor and reads
  one exact 496-byte composite request: 304-byte keyring followed by 192-byte
  anchor (496 bytes total). Both are root-signed; the anchor must match the new
  keyring, carry a positive sequence and encode absent state with zero state
  generation and zero state hash. `keyring-update` requires an authenticated
  existing keyring and effective anchor, a strictly higher keyring generation
  with R29-B additive/sticky-revocation semantics, and a strictly higher anchor
  sequence; its anchor binds the new keyring and the current state (or absent
  state).
- `activate`, `upgrade` and `rollback` read one exact 408-byte composite request:
  the 216-byte release-key-signed state followed by a 192-byte root-signed
  anchor matching the current keyring and the new state, with a strictly higher
  anchor sequence than the current effective anchor. A state-only 216-byte
  request is rejected. Success acknowledges the 216-byte state record.
- Keyring bootstrap/update stages private mode-0600 keyring and anchor pending
  records with fsync, commits the keyring atomically by `renameat2` (no-replace
  when absent), then commits the anchor atomically with fsync of both
  directories. State transitions clean stale bounded pending state and
  finalize/clean pending anchor only after composite request authentication,
  stage state-pending then anchor-pending with fsync, commit the state
  atomically with parent fsync, then commit the anchor atomically with
  anchor-directory fsync, and only then acknowledge. Unsafe pending residue is
  left intact; only authenticated private regular single-link mode-0600
  residue of at most 304 bytes (keyring), 192 bytes (anchor) or 216 bytes
  (state) is removed after request authentication.
- Crash recovery: the committed anchor must authenticate and match the current
  keyring and state. Otherwise a valid root-signed anchor pending record is
  effective only when it matches the current keyring and current state and
  either no committed anchor exists or its sequence is strictly greater than
  the committed anchor sequence. Read-only commands accept it and report it on
  `anchor-status`; the next authenticated state or keyring mutation finalizes
  it atomically and fsyncs the anchor directory before staging its own records.
  Rotating or revoking keys, including revoking the current state signer or all
  keys, keeps root-signed keyring/anchor authority available while state
  authority fails closed as specified.

Acceptance:
- Deterministic literal-byte ELF and hex; dynamic dependencies exactly
  `libsodium.so.23` plus glibc/loader; no W+X, no executable stack, RELRO.
- Exact RC1/RC2 publish, keyring bootstrap with composite root-signed anchor,
  status, signed activate, upgrade, rollback, deactivate, direct RC2
  activation/deactivation, active Core version/catalog/build/inspect parity,
  keyring update, anchor-status, rotation to keys B/C, revocation, final
  all-revoked keyring with state authority fail-closed and anchor still
  root-authenticated.
- All 496 bytes of keyring bootstrap/update composite requests, all 408 bytes
  of state composite requests, all 304 bytes of committed keyring, all 192
  bytes of committed anchor and all 216 bytes of committed state mutations fail
  with no committed mutation. Wrong root/release signer, revoked/inactive/
  unknown key, state-only framing, signed semantic negatives, parent/anchor
  identity mismatch, keyring/anchor/state binding mismatches, sequence
  monotonicity, metadata faults, pending residue, tree mutations, corrupt
  current/previous/successor and active Core admission under Landlock read
  confinement.
- Parent-only keyring rollback, anchor-only rollback, state-only rollback and
  compound domain-binding rollback are explicitly detected; orphan anchor,
  missing anchor and pending anchor recovery/finalization are tested.
  Coordinated rollback of both directories together remains out of scope and
  documented. External hardware/remote monotonic roots, production key custody
  and online revocation freshness are not claimed.
- Real SIGKILL/probe checkpoints for keyring, anchor, state and state-anchor
  commits (24 marks) plus injected keyring/anchor/state/state-anchor
  file/parent fsync denial; lock contention on both directories;
  unlink/rename/fsync denial; independent Python root/release oracle with
  state-bound anchors; old R28-C/R28-E/R29-A/R29-B/R29-C domains and managers
  fail closed on the new domain and the new manager rejects old domains.
- Preserve exact frozen RC1/RC2, R28-A/B/C/D/E, R29-A, R29-B and R29-C
  artifacts and replay R29-C, R29-B and R29-A regressions. No C benchmark,
  production key custody, online revocation feed, external hardware monotonic
  root, coordinated two-directory rollback protection or
  physical/desktop/provider acceptance claim.
