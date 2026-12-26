# R28-N · Detached host-overlay native bootstrap ABI

Linux x86-64 static literal executable specialization of R28-K frozen bootstrap byte templates. No compiler, assembler, interpreter or native runtime library for admission, installation, verification or recovery. Obtain detached bootstrap binary identities and overlay archive digest independently via a trusted channel; this public laboratory archive is digest-pinned, not separately signed.

All commands require exactly one selector, open FD0/1/2 and FD3 already-open caller-owned private 0700 installation parent. Both tools close unrelated descriptors, reopen FD3 and acquire exclusive nonblocking flock for their operation. Same-UID cooperating administration only. Fixed slots:
- Stage: `.pz-dbes-host-overlay-stage-1.1.0-lab.1`
- Final: `project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64`
- Retained: `.pz-dbes-host-overlay-retained-1.1.0-lab.1`

| Identity | Value |
|---|---|
| Compressed archive | 28,645 B |
| SHA-256 | `8ae67df476db0e982346e8a19ca3c99a34d637d77d6095fe3880cea60fa0d7b4` |
| Expanded USTAR | 102,400 B |
| Expanded SHA-256 | `aab7f8dec75c9c182f4bdb56fea22f12f276f14f15312384ee354e5778fdaf89` |
| Manifest SHA-256 | `f0633deea210e89ee6f69d08960d51371a060c7a9a4fc642f35729f4e5c41c6d` |

| dbes-host-overlay-deploy selector | Effect / success stdout |
|---|---|
| admit | Exact compressed/expanded input, no write; ADMITTED + space + compressed SHA + LF |
| stage | Exact EOF, sealed native gzip decoder, fixed archive offsets and names, exclusive extraction, file/dirs/parent fsync; STAGED + space + stage + LF |
| publish | Reverify/resync exact stage, inode-guarded no-replace rename, parent fsync; PUBLISHED + space + final + LF |
| inspect | Pair-local exact read-only check; EMPTY or OBSERVED_STAGE / OBSERVED_PUBLISHED + space + fixed name + LF |
| sync-published | Stage absent, exact final recheck, resync files/dirs/parent; SYNCED + space + final + LF |

Input and decoder memfds sealed, child supervision via pidfd/timerfd, exact SHA-256 on canonical input and output before any staging writes. The 2 MiB bounded inherited stack holds disjoint input/expanded buffers. Original 965-byte SDK SHA body reused unchanged for both archive and member hashes; overlay below 1 MiB cap. 13 files/4 directories, exact metadata, owner, counts, regular type, single link, size/hash, nofollow and pre/post member checks. No overlay member executed by bootstrap.

`dbes-host-overlay-recovery inventory`: 104 bytes, magic `PZHOIR01` (distinct from R28-K PZCPIR01), followed by three 32-byte little-endian records in stage/final/retained order: u32 status (0 absent, 1 exact, 2 owned mode-0700 unverified directory, 3 unsafe), u32 reserved zero, u64 dev, u64 inode, u32 mode, u32 uid. Absent record all zero. This is a local observation, not a signature. `retain`/`restore`: exactly 16 raw dev+inode bytes LE and EOF; final absent, unsafe roots refusal, identity-guarded nonreplace rename and parent fsync. Retain preserves exact or unverified stage, restore permits exact retained only. Success RETAINED/RESTORED + LF. No deletion, automatic repair or activation. Commands return 0 success or 1 refusal; a failure after rename is not rollback, inventory/resync first. Inspect ignores retained slot.

## Compatibility and trust

Manifest and detached BOOTSTRAP.json pin R28-K control archive/manifest, exact R28-L dispatcher, active R28-F 1.1 archive, 712-byte signed snapshot and both author versions. Packaged R28-M host scripts and dispatcher exactly match parent source bytes; host default relative layout resolves packaged dispatcher. Runtime R28-M again checks installed control/active authority, but host source and interpreter remain trusted; bootstrap inspection does not seal Python scripts into the interpreter or maintain operation-long overlay locks. Use immutable trusted overlay and separate authorities per R28-M. R28-O should qualify verified host-overlay execution admission. No production signature, hostile same-UID, mount namespace or physical power-loss guarantee.
