# R28-H separate DBES 1.1 anchored release authority ABI

Profile 1 is the exact frozen 1.0 RC2 baseline, profile 2 the exact R28-F
1.1.0-rc.1-lab candidate; previous R29-D state/trust authority remains
unchanged and can coexist using its own filenames and public key. The native
manager `dbes-transition-11` requires two
separate caller-owned private directories: the managed parent on FD3 and the
external anchor directory on FD4. Both must be mode 0700, owned by the caller
and have distinct device/inode identities. The manager closes all inherited
descriptors at or above 5, opens private close-on-exec directory descriptions for both locked directories,
locks both exclusively, and leaves stdio intact. FD3/FD4 are the only caller
descriptors used; no shared secret or caller-supplied key descriptor is
accepted. Before executing a Core memfd it duplicates it to FD3 and closes
descriptors at or above 4.

Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
`core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
`keyring-bootstrap`, `keyring-update`, `anchor-status`.

## Root-signed keyring `.pz-dbes-keyring-11-v1`

The committed keyring file is exactly 304 bytes, mode 0600, regular,
single-link, owned by the caller, and bound to both the parent and anchor
directory identities:

- Bytes 0-7: magic `PZDBKR04`
- Bytes 8-15: little-endian u64 generation, nonzero
- Bytes 16-23 / 24-31: managed parent device / inode
- Bytes 32-39 / 40-47: anchor directory device / inode
- Bytes 48-239: four 48-byte slots; each slot is u64 key id, u64 status
  (0 empty, 1 active, 2 revoked), 32-byte Ed25519 release public key
- Bytes 240-303: Ed25519 signature over bytes 0-239 by the embedded laboratory
  root public key

The only embedded authority is the public laboratory root key
`2628d9c7df540cc05231aa0001c1fa8b0d71a2c0340791d6d4d7b9f4d9d93e34`.
No private root/release seed bytes are embedded. External oracle uses public deterministic laboratory seed labels; these provide no production security. Empty
slots require zero id and public key; nonempty slots require a nonzero id and
public key; nonempty ids and public keys must be unique and at least one slot
must be nonempty. Parent/anchor identity, slot encoding and root signature are
checked before the keyring is used.

## Root-signed external anchor `.pz-dbes-anchor-11-v1`

The anchor file in the FD4 anchor directory is exactly 192 bytes, mode 0600,
regular, single-link, owned by the caller, and bound to both directory
identities, the exact keyring record and the exact state record:

- Bytes 0-7: magic `PZDBAN03`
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
mismatched, the manager accepts an authenticated `PZDBAN03` record from
`.pz-dbes-anchor-pending-11-v1` in the anchor directory only when it matches the
current keyring and current state and, if a committed anchor exists, has a
strictly higher sequence. Read-only commands treat that pending anchor as
effective and `anchor-status` reports it; the next authenticated state or
keyring mutation finalizes it atomically and fsyncs the anchor directory before
staging its own records. An invalid committed anchor fails closed. When the committed anchor does
not match, an unsafe/invalid pending record cannot recover it. When committed
anchor already matches, read-only commands ignore stale pending residue, and
authenticated mutation refuses unsafe or oversize pending residue. A missing keyring with a committed anchor/state fails
closed; a missing anchor with a keyring fails closed unless an authenticated
matching pending anchor is present.

## Release-key state `.pz-dbes-active-11-v1`

The committed state record is exactly 216 bytes:

- Bytes 0-7: magic `PZDBAC07`
- Bytes 8-15: little-endian u64 generation, nonzero and strictly increasing
- Bytes 16-23: u64 release key id selected from the keyring
- Bytes 24-31: current profile id (0 inactive, 1 frozen 1.0 RC2, 2 1.1 RC1-lab)
- Bytes 32-39 / 40-47: parent device / inode
- Bytes 48-55 / 56-63 / 64-95: current device / inode / pinned SHA-256
- Bytes 96-103 / 104-111 / 112-119 / 120-151: previous id / device / inode /
  pinned SHA-256
- Bytes 152-215: Ed25519 signature over bytes 0-151 by the selected active
  release public key in the authenticated keyring

A state record is accepted only when its key id selects an active (not revoked
or empty) keyring slot and its signature verifies with that key. A state signed
by a revoked or unknown key fails closed, including for read-only status and
Core commands. Transition semantics follow the bounded profile pair:
`activate` enters profile 1 or 2 from inactive with no previous; `upgrade`
moves exact active RC2 baseline to exact new candidate and binds previous RC2;
`rollback` restores that exact baseline or deactivates if no previous, even
with corrupt/missing current target. Target roots at fixed published names
require absent respective stage and exact metadata/identity/byte hashes.
Shared nonblocking root locks remain held across verification/commit,
including both roots during upgrade. Mutations fsync each verified target
file, all directories, and the parent before committing state. Read-only
status/Core verify without fsync. Core is exact frozen `r25g/pz-core` or
current `sdk/bin/pz-core` respectively (same pinned bytes).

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
(`.pz-dbes-keyring-pending-11-v1` in the parent and `.pz-dbes-anchor-pending-11-v1`
in the anchor directory) with fsync, stages both, fsyncs both pending directories before committing the keyring
atomically by `renameat2` (no-replace when absent) with parent fsync, then
commits the anchor atomically by `renameat2` (no-replace when absent) with
anchor-directory fsync. State transitions authenticate the composite request,
clean bounded stale pending state and finalize/clean pending anchor, stage a
private mode-0600 state pending record in the parent and an anchor pending
record in the anchor directory with fsync, fsync both pending directories, commit the state atomically by
`renameat2` with parent fsync, then commit the anchor atomically by `renameat2`
with anchor-directory fsync, and only then acknowledge. Pending cleanup happens
only after authentication and unlinks only a private regular single-link
mode-0600 file of at most 216 bytes (state), 304 bytes (keyring) or 192 bytes
(anchor); unsafe residue is retained. Active transitions retain the source and target root locks through state
commit. Before sealed Core execution all higher descriptors are closed.

Previous 1.0 signed domains use different names, public root and magic;
no implicit migration or authorization transfer. Copying old signed
records into the new names or new records into old names fails closed.
Old manager ignores new names; new manager ignores old names.
Commands accept exactly the documented request sizes followed by EOF.
Exit 0 success and exact record or EMPTY LF output as appropriate;
exit 1 refusal/ordinary failure. A failed acknowledgement after a commit
is ambiguous; inspect keyring/status/anchor and use next authenticated
request to finalize recoverable pending anchor, not blind rollback.
Active Core commands seal exact verified Core ELF into a memfd and execute
via execveat with fixed command and empty environment.

Lab trust only: manager's direct runtime dependency is host
libsodium.so.23 plus trusted loader/libc; use a trusted sanitized
environment (no untrusted loader injection). Caller controls distinct
private directories, cooperative locks, and mounts; excludes malicious
same-UID or root modifications. External anchor detects standalone
state/keyring/anchor rollback, not coordinated replay of both
directories, inode reuse or hostile storage. Sequence and generation
values are positive signed-64-bit range; state increments exactly one,
keyring generation and anchor sequence strictly increase. No hardware
monotonic root, production key custody, physical power-loss, hosted AI,
or OS acceptance claimed. Separate lifecycle authorization applies only
to these exact releases; no generic installer or arbitrary app execution.
