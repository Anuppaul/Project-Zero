# R29-G — Native release-state signer rotation

The R29-F release manager required an actual activate/upgrade/rollback to
move the current state to a different release signing key. R29-G adds
`rekey-state` to `dbes-transition-rekey` so an owner can rotate the state
signer without changing the current or previous installed release.

Use the existing private parent FD3 and external anchor FD4. The command
reads one exact 408-byte request on stdin followed by EOF: the 216-byte
PZDBAC06 state signed by the new active release key, followed by the 192-byte
PZDBAN02 root-signed anchor that binds the exact new state and current
keyring. It requires a valid existing state (active or inactive), both
existing directory leases and the existing effective-anchor verification.

Native admission:

1. Verify the old state signature under the current authenticated keyring.
2. Authenticate the new state using a different active key in that same
   keyring; authenticate and bind its root-signed anchor.
3. Require exactly old state generation + 1, a strictly increasing anchor
   sequence, and byte equality for state offsets 24–151: current and
   previous profile IDs, parent/profile identities and pinned hashes.
4. Verify the exact currently active installed tree if a profile is active.
5. Use the inherited synced state/anchor transaction and acknowledge only
   the exact 216-byte new signed state on success.

Workflow: add the new active key through the existing signed
`keyring-update`, invoke `rekey-state`, verify `snapshot`, then revoke the
old key through a new root-signed keyring update. The test demonstrates that
Core remains available and the retained previous release can still be used
for rollback. A separately signed inactive state can also be rekeyed; core
execution remains refused. The earlier emergency-revocation/fail-closed
behavior is not changed: revoking the current signer before rekeying may
still make that state unusable.

Exit 1 signifies validation refusal or an uncertain I/O result. After a
failed commit, use `snapshot`: if the old state is current the exact valid
request can retry; if the new state is current with a pending anchor, use
R29-F `recover-anchor` with the exact signed anchor. Do not replay an
already committed transition. The state report is signed as before; there
is no new trust root or private key.

## Direct machine-code provenance

The frozen R29-F executable is unchanged. A 238-byte literal extension in
unused RX first-page padding after the dynamic tables redirects three
pinned native branch sites, reusing existing request/signature/transaction
logic. No ELF header or dynamic table changes; all 14 inherited commands
remain. The ELF size remains 69,808 bytes, no new native dependencies,
non-executable stack and no W+X segment.

## Verification

```sh
./r29g/verify.sh
```

Requires x86-64 Linux, libsodium.so.23, Python cryptography for the external
public-lab oracle, process-local seccomp filters and the frozen archives.
67 inherited R29-F/R29-E check groups replay against the new native image.
41 new rekey groups execute actual RC1/RC2 installation, key rotation and
revocation, valid/invalid requests, active-target refusal, loss of state and
anchor rename, pending recovery and acknowledgment EIO. Both installed
release trees preserve exact bytes, modes and inode identities through the
rekey/revoke and rollback workflow. No compiler or assembler is used.

The tests use public lab keys and disposable private directories. They
qualify cooperative local behavior, not hostile same-UID protection,
physical power-loss durability, production signing or independent audit.
The 683 R29-D groups are not independently replayed in this milestone.

[Evidence](observation.json) · [Source pins](SOURCE-SHA256SUMS)
