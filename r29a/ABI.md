# R29-A public-key transition ABI

The exact RC1 and RC2 distributions, commands and Core product version are
unchanged from R28-E. The native manager `dbes-transition-pk` requires a private
caller-owned parent directory on FD3 and does not read FD4 authority. It closes
all descriptors above 3 during startup, opens/directories with no-follow and
close-on-exec semantics, locks the parent exclusively and leaves stdio intact.

Commands: `status`, `activate`, `upgrade`, `rollback`, `core-version`,
`core-catalog`, `core-build`, `core-inspect`.

State filenames remain `.pz-dbes-active-v1` and `.pz-dbes-active-pending-v1`.
The committed record is exactly 208 bytes:

- Bytes 0-7: magic `PZDBAC03`
- Bytes 8-15: little-endian u64 generation, nonzero and non-decreasing
- Bytes 16-23: current profile id (0 inactive, 1 RC1, 2 RC2)
- Bytes 24-31 / 32-39: parent device / inode
- Bytes 40-47 / 48-55 / 56-87: current device / inode / pinned SHA-256
- Bytes 88-95 / 96-103 / 104-111 / 112-143: previous id / device / inode / pinned SHA-256
- Bytes 144-207: Ed25519 signature over bytes 0-143 using the pinned public key

Inactive slots require zero id/device/inode/hash. Active slots require the exact
pinned profile hash and matching directory identity; previous is either absent
or RC1 while current is RC2. The pinned key is
`7016dbb47a6bfa41380e6a4c70ed8978b38d8ce7fc36ff227288868ecd00c80e`, a public
laboratory test identity only. The manager authenticates semantic constraints
before verifying the signature and authorizes state only after signature
verification, generation and direction checks.

Transitions: `activate` enters RC1 or RC2 only from an inactive state with no
previous release; `upgrade` moves exact active RC1 to exact RC2 and binds the
retained previous RC1 identity; `rollback` restores retained RC1 or deactivates
without requiring the current target to remain readable. Both source and target
trees are verified for upgrade/rollback; active status and Core admission verify
the active tree. New state is written to the pending scratch file, synced,
renamed atomically (no-replace when inactive) and the parent is synced. Pending
cleanup occurs only after authentication and only unlinks a private regular
single-link mode-0600 file of at most 208 bytes; unsafe residue is left intact.

Legacy 120-byte and 176-byte HMAC states are rejected; new signed records with
old magic are rejected; R28-C and R28-E managers fail closed on a v3 state.
Active Core commands seal the exact verified Core ELF into a memfd and execute
it via `execveat` with a fixed command argument and empty environment.
