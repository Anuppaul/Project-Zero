# R29-D anchored root-signed keyring and state transition ABI

The exact frozen RC1 and RC2 distributions, Core outputs and existing commands
are retained. The native manager `dbes-transition-keyring` requires two
separate caller-owned private directories: the managed parent on FD3 and the
external anchor directory on FD4. Both must be mode 0700, owned by the caller
and have distinct device/inode identities. The manager closes all inherited
descriptors at or above 5, sets close-on-exec on stdio and the caller
descriptors, opens private duplicate descriptors for both locked directories,
locks both exclusively, and leaves stdio intact. FD3/FD4 are the only caller
descriptors used; no shared secret or caller-supplied key descriptor is
accepted. Before executing a Core memfd it duplicates it to FD3 and closes
descriptors at or above 4.

Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
`core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
`keyring-bootstrap`, `keyring-update`, `anchor-status`.

## Root-signed keyring `.pz-dbes-keyring-v1`

The committed keyring file is exactly 304 bytes, mode 0600, regular,
single-link, owned by the caller, and bound to both the parent and anchor
directory identities:

- Bytes 0-7: magic `PZDBKR03`
- Bytes 8-15: little-endian u64 generation, nonzero
- Bytes 16-23 / 24-31: managed parent device / inode
- Bytes 32-39 / 40-47: anchor directory device / inode
- Bytes 48-239: four 48-byte slots; each slot is u64 key id, u64 status
  (0 empty, 1 active, 2 revoked), 32-byte Ed25519 release public key
- Bytes 240-303: Ed25519 signature over bytes 0-239 by the embedded laboratory
  root public key

The only embedded authority is the public laboratory root key
`4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327`.
Private root/release seeds are not embedded or stored in the repository. Empty
slots require zero id and public key; nonempty slots require a nonzero id and
public key; nonempty ids and public keys must be unique and at least one slot
must be nonempty. Parent/anchor identity, slot encoding and root signature are
checked before the keyring is used.

## Root-signed external anchor `.pz-dbes-anchor-v1`

The anchor file in the FD4 anchor directory is exactly 192 bytes, mode 0600,
regular, single-link, owned by the caller, and bound to both directory
identities, the exact keyring record and the exact state record:

- Bytes 0-7: magic `PZDBAN02`
- Bytes 8-15: little-endian u64 sequence, positive
- Bytes 16-23 / 24-31: managed parent device / inode
- Bytes 32-39 / 40-47: anchor directory device / inode
- Bytes 48-55: little-endian u64 keyring generation
- Bytes 56-87: SHA-256 of the full 304-byte keyring record
- Bytes 88-95: little-endian u64 state generation (zero iff no state)
- Bytes 96-127: SHA-256 of the full 216-byte state record (zero iff no state)
- Bytes 128-191: Ed25519 signature over bytes 0-127 by the embedded laboratory
  root public key

The state binding is canonical: state generation zero requires an all-zero
state hash and denotes absent state; otherwise the state generation must be
nonzero and both fields must match the current state record's generation and
exact 216-byte SHA-256. The committed anchor must match the current keyring and
current state (or absent state). If the committed anchor is absent or
mismatched, the manager accepts an authenticated `PZDBAN02` record from
`.pz-dbes-anchor-pending-v1` in the anchor directory only when it matches the
current keyring and current state and, if a committed anchor exists, has a
strictly higher sequence. Read-only commands treat that pending anchor as
effective and `anchor-status` reports it; the next authenticated state or
keyring mutation finalizes it atomically and fsyncs the anchor directory before
staging its own records. An invalid committed anchor or unsafe/invalid pending
residue fails closed. A missing keyring with a committed anchor/state fails
closed; a missing anchor with a keyring fails closed unless an authenticated
matching pending anchor is present.

## Release-key state `.pz-dbes-active-v1`

The committed state record is exactly 216 bytes:

- Bytes 0-7: magic `PZDBAC06`
- Bytes 8-15: little-endian u64 generation, nonzero and strictly increasing
- Bytes 16-23: u64 release key id selected from the keyring
- Bytes 24-31: current profile id (0 inactive, 1 RC1, 2 RC2)
- Bytes 32-39 / 40-47: parent device / inode
- Bytes 48-55 / 56-63 / 64-95: current device / inode / pinned SHA-256
- Bytes 96-103 / 104-111 / 112-119 / 120-151: previous id / device / inode /
  pinned SHA-256
- Bytes 152-215: Ed25519 signature over bytes 0-151 by the selected active
  release public key in the authenticated keyring

A state record is accepted only when its key id selects an active (not revoked
or empty) keyring slot and its signature verifies with that key. A state signed
by a revoked or unknown key fails closed, including for read-only status and
Core commands. Transition semantics are otherwise the R29-A bounded profile:
`activate` enters RC1/RC2 from inactive with no previous; `upgrade` moves exact
active RC1 to exact RC2 and binds previous RC1; `rollback` restores retained RC1
or deactivates even with unreadable current target. Active status and Core
admission verify the exact active tree; upgrades verify source and target.

## Bootstrap, update, transition and atomicity

`keyring-bootstrap` requires no committed keyring, state or anchor and reads one
exact 496-byte composite request: the 304-byte root-signed keyring followed by
the 192-byte root-signed anchor matching that keyring and encoding absent state
(zero state generation and zero state hash). `keyring-update` requires an
authenticated existing keyring and effective anchor, a strictly higher keyring
generation with R29-B additive/sticky-revocation semantics, and a strictly
higher anchor sequence; its anchor binds the new keyring and current state (or
absent state). Both authenticate the complete composite request before cleaning
any pending residue.

State mutations (`activate`, `upgrade`, `rollback`) read one exact 408-byte
composite request: the 216-byte release-key-signed state followed by the
192-byte root-signed anchor matching the current keyring and the new state,
with a strictly higher anchor sequence than the current effective anchor.
State-only 216-byte requests and malformed framing fail closed without
mutation. Success emits only the 216-byte state record.

Keyring bootstrap/update writes private mode-0600 pending records
(`.pz-dbes-keyring-pending-v1` in the parent and `.pz-dbes-anchor-pending-v1`
in the anchor directory) with fsync, stages both, commits the keyring
atomically by `renameat2` (no-replace when absent) with parent fsync, then
commits the anchor atomically by `renameat2` (no-replace when absent) with
anchor-directory fsync. State transitions authenticate the composite request,
clean bounded stale pending state and finalize/clean pending anchor, stage a
private mode-0600 state pending record in the parent and an anchor pending
record in the anchor directory with fsync, commit the state atomically by
`renameat2` with parent fsync, then commit the anchor atomically by `renameat2`
with anchor-directory fsync, and only then acknowledge. Pending cleanup happens
only after authentication and unlinks only a private regular single-link
mode-0600 file of at most 216 bytes (state), 304 bytes (keyring) or 192 bytes
(anchor); unsafe residue is retained. Active state transitions close inherited
descriptors at or above 7 before mutation so the manager's private directory
descriptors remain usable.

Legacy 120-byte `PZDBAC01`, 176-byte `PZDBAC02` HMAC states, 208-byte
`PZDBAC03` signed states, 216-byte `PZDBAC04` R29-B states, 216-byte
`PZDBAC05` R29-C states, 288-byte `PZDBKR01` keyrings, 304-byte `PZDBKR02`
R29-C keyrings, 152-byte `PZDBAN01` R29-C anchors, committed-signed old-magic
records, and old R28-C/R28-E/R29-A/R29-B/R29-C managers fail closed on the v6
domain; no in-place migration is provided. The new manager also fails closed
on intact old R29-B and R29-C keyring/anchor/state domains. Active Core
commands seal the exact verified Core ELF into a memfd and execute it via
`execveat` with a fixed command argument and empty environment.
