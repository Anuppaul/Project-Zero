# R29-L — Unified native RC1/RC2 release-tree recovery

An additive successor to [R29-K](../r29k/README.md) with two profile-specific
native recovery images embedded in the same standalone release executable.
Both old deployers, archives, and R29-J bootstrap remain byte-identical.
The new recovery images adapt the R28-G literal machine-code verifier to
the exact RC1/RC2 catalogs (89/91 files and 28/29 directories respectively).
They include the exact pinned canonical native SHA-256 body. External
catalog extraction verifies the full compressed and expanded archive pins,
path uniqueness, parent structure, modes, counts and file bytes. No
compiler/assembler or Python runtime is used by the delivered release.

| Component | Bytes |
|---|---:|
| R29-K's five frozen embedded components | 462,562 |
| RC1 recovery | 37,320 |
| RC2 recovery | 38,147 |
| Updated dispatcher including ELF header | 2,211 |
| **Unified executable** | **540,240** |

Unified SHA-256:
`9777a5f647da09483ab425248a9f157d9287b1ab61297eef6196df6ba83aed50`.

## Native commands

The R29-K ABI is retained. For the following commands, FD3 is the existing
caller-owned mode-0700 managed directory. The dispatcher admits ordinary
open descriptors, clears unrelated descriptors and seals the exact
selected component before execveat with empty environment.
The recovery component uses an exclusive cooperative parent lease, shared
root locks while scanning and exclusive root lock for transfers/sync.
Run under owner-controlled quiescence; the older deployers respect the
parent lease but independent writers must also cooperate.

| Command (after `dbes-release rc1` or `dbes-release rc2`) | Effect |
|---|---|
| `inventory` | Read-only inventory of stage, published and retained names |
| `retain` | Move exact or unverified stage to absent retained slot |
| `restore` | Move only exact retained tree to absent stage slot |
| `sync-published` | Require absent stage and exact published tree, resync all files, directories bottom-up, then parent |
| `sync-retained` | With stage/final absent, resync retained root directory and parent without asserting recursive content durability |

The 104-byte inventory is `PZDBI01\0` then three 32-byte LE records
(stage, final, retained), each `<IIQQII`: state, reserved zero, device,
inode, mode, UID. State 0 absent (all other fields zero), 1 exact, 2 owned
private directory unverified (including lock/verification failure), 3
unsafe. Read-only observation is not a signature or proof of freshness.
For retain/restore stdin is exactly 16 LE bytes dev+inode from the source
record followed by EOF. No caller paths. Unsafe roots, conflicting slots,
wrong tokens, any final, lock contention or failed exact recheck refuse
transfer. Root identity is checked before and after no-replace rename.
No deletion/overwrite or automatic repair.

Successful mutations emit `RETAINED\n`, `RESTORED\n` or `SYNCED\n`
respectively. Recovery component returns 0 success, 1 refusal/I/O failure.
Dispatcher failure retains its existing exit 4. Failure may be after
rename and before parent sync: inspect inventory first, do not infer
rollback. For exact restored stage, publish revalidates and syncs it.
For committed publication with uncertain sync, use `sync-published`.
For retained residue with uncertain sync, use `sync-retained` only when
stage/final are absent. Retained incomplete bytes are not repaired or
recursively synced. A new stage can be deployed alongside a retained
incomplete tree; stage/publish never overwrite it. Only one retained slot.
Activation remains a separate signed transition via the bootstrap.

## Verification

```sh
./r29l/verify.sh
```

280 inherited groups (46 on the new unified image and 234 on frozen
components) plus 80 new groups. Both exact profile trees undergo actual
native retain, restore, publish and sync tests, including syscall-level
injected I/O failures before/after commit, incomplete stage preservation,
invalid tokens, slot collisions, root/parent locks, unsafe symlinks,
hardlinks, wrong modes, altered content and real ext4/tmpfs filesystem
execution. The isolated single release executable remains unchanged.

The dispatcher hex covers only the dispatcher ELF prefix; embedded
components are separately pinned, and rebuild compares the full image.
No malicious same-UID, physical power-loss, independent production trust,
signed distribution or desktop acceptance claim. Same platform and
runtime requirements as R29-K.
