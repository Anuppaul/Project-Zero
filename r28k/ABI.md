# R28-K detached native control-plane bootstrap ABI

Target Linux x86-64, static literal ELF, 4 KiB pages. New bootstrap
authority is distinct from the R28-F payload/RC2/R28-H state domains.
The archive is **digest-pinned, not independently signed**; obtain
bootstrap executable identity and archive digest via a trusted
channel. The exact installed R28-H/R28-J binary authority separately
authenticates signed payload activation and authoring. No circular pin:
the two bootstrap executables are outside the archive.

FD3 must be an already-open caller-owned private 0700 directory;
0–3 must exist. Both tools close extras and reopen FD3 with an
exclusive nonblocking flock. Same-UID cooperating writers only.
Fixed names:
- stage: `.pz-dbes-control-stage-1.1.0-lab.1`
- final: `project-zero-dbes-control-1.1.0-lab.1-linux-x86_64`
- retained: `.pz-dbes-control-retained-1.1.0-lab.1`

Exact compressed input: 478,431 bytes with SHA-256
`0a6d6d407bd81bce4794ff333b1da00bda9d36dcde712416f771af900cd8d3c7`.
Exact expanded USTAR: 860,160 bytes with SHA-256
`34577ef0980fe369fcf7b74b2050ee675d50823d8e5e1d6b7cffa3de2e0a142d`.
Manifest SHA-256
`f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58`.

| dbes-control-deploy selector | Effect and success stdout |
|---|---|
| admit | Exact archive + expanded digest, no writes; ADMITTED + space + compressed SHA + LF |
| stage | Exact EOF, sealed native decoder, fixed canonical-offset extraction, files/directories/parent fsync; STAGED + space + stage + LF |
| publish | Exact stage recheck, resync and identity-guarded no-replace rename, parent fsync; PUBLISHED + space + final + LF |
| inspect | Pair-local read-only exact check; EMPTY or OBSERVED_STAGE / OBSERVED_PUBLISHED + space + name + LF |
| sync-published | Stage absent, exact final recheck, files/directories/parent fsync; SYNCED + space + final + LF |

The archive has 21 files and 5 directories including root. The native
installer does not parse untrusted TAR paths: fixed names, offsets,
modes, sizes and file digests are embedded from the exact pinned
canonical archive. It checks ownership, type, mode, single link,
length, SHA-256, directory entry count, nofollow and pre/post
file metadata. Native decoder is the exact 3,533-byte R23-KE gzip
component in sealed executable memfd; input is also sealed, and
decoder has 30-second pidfd/timerfd supervision. Expanded and
compressed buffers are disjoint; the 2 MiB stack frame remains
bounded. The existing private 4 MiB SHA-cap derivative changes
only byte offset 0x17; canonical SHA used for member checks unchanged.
No installed member is executed by admission or installation.

`dbes-control-recovery inventory` produces 104 bytes, magic
`PZCPIR01`, followed by three 32-byte little-endian records for
stage, final, retained: u32 status (0 absent, 1 exact, 2 owned
mode-0700 dir unverified, 3 unsafe), u32 zero reserved, u64 dev,
u64 inode, u32 mode, u32 uid. Absent record all zero. Read-only
observation under parent lock, not an authenticated state record.
`retain` and `restore` accept exactly 16 bytes dev+inode LE
followed by EOF. Retain moves exact or unverified stage to absent
retained; restore moves only exact retained to absent stage.
Final must be absent, unsafe roots block mutation. Reopen/lock
source, verify identity, no-replace rename, fsync parent. Success
RETAINED or RESTORED + LF. Neither command deletes, repairs or
activates. Inspect ignores retained slot; stage retry can preserve
incomplete retained bytes.

Exit 0 success, exit 1 refusal/failure, ordinary failure stdout
empty. If failure follows rename, inventory first and do not infer
rollback. No physical power-loss durability claim. No native
automatic signing (separate public lab fixture external only).
Control plane remains trusted after installation; run exact inspect
before trusted execution. Installed administrative commands use
their unchanged upstream ABIs. No hostile same-UID/mount defense,
production signing, cross-distro security attestation or update
service. Keep managed payload and output authority outside control
tree; do not write logs/cache into any exact installed tree.
