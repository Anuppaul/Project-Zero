# R29-B public-key keyring transition ABI

The exact frozen RC1 and RC2 distributions, Core outputs and existing commands
are retained. The native manager `dbes-transition-keyring` requires a private
caller-owned parent directory on FD3. It closes all descriptors at or above 4
during startup, uses no-follow/close-on-exec opens, locks the parent exclusively
and leaves stdio intact. FD3 is the only caller descriptor used; no shared
secret or caller-supplied key descriptor is accepted.

Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
`core-catalog`, `core-build`, `core-inspect`, `keyring-status`,
`keyring-bootstrap`, `keyring-update`.

## Root-signed keyring `.pz-dbes-keyring-v1`

The committed keyring file is exactly 288 bytes, mode 0600, regular, single-link,
owned by the caller, and bound to the parent device/inode:

- Bytes 0-7: magic `PZDBKR01`
- Bytes 8-15: little-endian u64 generation, nonzero
- Bytes 16-23 / 24-31: parent device / inode
- Bytes 32-223: four 48-byte slots; each slot is u64 key id, u64 status
  (0 empty, 1 active, 2 revoked), 32-byte Ed25519 release public key
- Bytes 224-287: Ed25519 signature over bytes 0-223 by the embedded laboratory
  root public key

The only embedded authority is the public laboratory root key
`4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327`.
Private root/release seeds are not embedded or stored in the repository. Empty
slots require zero id and public key; nonempty slots require a nonzero id and
public key; nonempty ids and public keys must be unique and at least one slot
must be nonempty. Parent identity, slot encoding and root signature are checked
before the keyring is used.

`keyring-bootstrap` installs a root-signed keyring only when no keyring and no
state exist. `keyring-update` requires an authenticated existing keyring and a
strictly higher generation. Every old nonempty key id must remain with the same
public key; revoked keys remain revoked; newly added keys must be active.
Rotation is additive and an all-revoked keyring is representable, causing all
state authority to fail closed. Keyring commands authenticate the keyring first;
`status`/`core-*` fail closed if a keyring is missing or invalid.

## Release-key state `.pz-dbes-active-v1`

The committed state record is exactly 216 bytes:

- Bytes 0-7: magic `PZDBAC04`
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

New state/keyring records are written to `.pz-dbes-active-pending-v1` /
`.pz-dbes-keyring-pending-v1`, synced, atomically installed with `renameat2`
(no-replace when absent) and parent-synced. Pending cleanup happens only after
authentication and unlinks only a private regular single-link mode-0600 file of
at most 216 bytes (state) or 288 bytes (keyring); unsafe residue is retained.

Legacy 120-byte `PZDBAC01`, 176-byte `PZDBAC02` HMAC states, 208-byte
`PZDBAC03` signed states, signed old-magic records and old R28-C/R28-E/R29-A
managers fail closed on the v4 domain; no in-place migration is provided.
Active Core commands seal the exact verified Core ELF into a memfd and execute
it via `execveat` with a fixed command argument and empty environment.
