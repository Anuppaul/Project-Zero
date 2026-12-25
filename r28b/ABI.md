# PZ-DBES admission/deployment ABI — exact RC1 lab profile
Linux x86-64, static ELF, no dynamic loader or compiler. Install authority is an already-open FD 3 to a caller-owned private mode 0700 directory on a filesystem supporting flock, fsync and renameat2(RENAME_NOREPLACE). All operations require valid FDs 0–3, close inherited FDs >=4 and take an exclusive nonblocking flock on a fresh directory description. Caller must exclude uncooperative writers, mount changes, parent replacement, and same-UID adversaries. Not a privileged installer or process sandbox. Run as the intended nonprivileged owner. No supplied paths, no recursive deletion.

Fixed entries:
- stage: `.pz-dbes-stage-1.0.0-rc.1-lab`
- final: `project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64`
- retained: `.pz-dbes-retained-1.0.0-rc.1-lab`

## dbes-deploy
Exactly one argument. stdin for admit/stage must be the entire exact 119996-byte compressed archive followed by EOF. An extra byte is refused. Independently pinned compressed SHA-256 b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f; expanded 604160 bytes SHA-256 3835ab2c65683bbc70c5b6d4280e6f161a0a51cacf30627bdab888aecc30a008. Pins are embedded in the trusted executable, not taken from the archive. Uses exact pinned native gzip decoder via sealed memfd and SHA-256 body, bounded decoder child timer (30 s), pidfd/wait and parent death guard. No installed executable is run during verification. Outer parent input and filesystem calls are not deadline-bound.

| Command | Effect | Success stdout |
|---|---|---|
| admit | Hash, sealed decode, expanded hash only; no namespace write | ADMITTED followed by space and compressed SHA-256, LF |
| stage | Refuse existing stage/final; create exclusive tree using frozen validated offsets, exact 89 files/28 directories, fsync files, verify, fsync bottom-up and parent | STAGED followed by space and stage name, LF |
| publish | Reverify exact stage; fsync all files/dirs; compare root identity, rename no-replace; check resulting root identity and fsync parent | PUBLISHED followed by space and final name, LF |
| inspect | Read-only exact check: neither stage nor final => EMPTY; exactly one valid => OBSERVED_STAGE or OBSERVED_PUBLISHED plus space and name; both or invalid => refusal | LF terminated |

Exact tree checks enforce expected path count for every directory, file type, mode, effective owner, single link, byte count and SHA-256; no symlinks or special files. Root 0700, children 0755, file modes pinned from R28-A. Fixed tree verification is not a generic TAR validator. Input archive cannot choose paths or metadata. External metadata layout is verified against R28-A independent parser before construction. Stage/publish acknowledgments follow fsync; a failure after a mutation is not proof no mutation occurred. Inspect ignores retained; use recovery inventory for all three names.

## dbes-recovery
Exactly one argument: inventory, retain, restore. Inventory output: 104 bytes, magic `PZDBI01\0`, then stage/final/retained records in that order. Each 32-byte little-endian record: u32 state (0 absent, 1 exact, 2 owned mode-0700 directory unverified, 3 unsafe), u32 zero reserved, u64 dev, u64 inode, u32 raw mode, u32 uid. Absent records all zero. Snapshot only under cooperative lock; no mutation. A read verification failure reports unverified, not exact.

Retain/restore stdin: exactly 16 bytes little-endian dev+inode from selected inventory record then EOF. Retain moves stage (exact or unverified) to absent retained. Restore moves retained only if exact to absent stage. Both require final absent and no unsafe root, recheck identity/target absence and use no-replace rename with parent fsync. Success: RETAINED or RESTORED plus LF. No deletion, no auto-repair, no activation/rollback of published final. One retained slot; operator must decide what to do with residue. Guard is identity, not authentication or a content digest of unverified residue.

Both exits: 0 success, 1 refusal/failure, no diagnostic stdout on ordinary pre-ack failure; partial acknowledgment possible on output failure. Do not infer state from exit alone; use inventory after any uncertain operation. Not a signed production release. Trust in installer binary is out-of-band; no production signing credentials, hostile namespace, full sandbox, arbitrary version, crash-power durability, or physical desktop acceptance claimed.
