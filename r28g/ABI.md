# PZ-DBES 1.1 exact-candidate lifecycle ABI (unsigned lab)
Linux x86-64, static ELF, 4 KiB pages. Run as intended owner, no elevated
installation required. An already-open FD3 to a caller-owned mode-0700
directory is sole filesystem authority. FDs 0–3 must exist; extras
closed. Fresh parent description takes exclusive nonblocking flock.
Roots use nonblocking shared locks for inspection/inventory and exclusive
locks for stage/publish/sync/retain/restore. Cooperating writers must
honor these locks; caller excludes same-UID uncooperative modifications,
mount/namespace changes and parent replacement. No generic installer.

Fixed names in FD3:
- stage: `.pz-dbes-stage-1.1.0-rc.1-lab`
- final: `project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64`
- retained: `.pz-dbes-retained-1.1.0-rc.1-lab`

Exactly one argument. `admit` and `stage` accept 222799 exact gzip bytes
followed by EOF; any excess/refused digest causes no stage creation.
Compressed SHA-256 b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5;
expanded 1310720 B SHA-256 ed1a932c29dd6a8ded1da5bd381fb9096638531bfb5ce702b9fecc903fefeb9e.
Independently pinned exact 3533-byte native gzip decoder, sealed memfd
input/code, 30-second decoder child timer, PID guard, separate captured
output and diagnostic streams. No candidate executable is run.
Private SHA-256 derivative changes only offset 0x17 from 0x10 to 0x40
(4 MiB limit); frozen SDK SHA component is unchanged and used for file
digests. Native extraction uses trusted canonical offsets and fixed
names, not untrusted TAR path/permission interpretation.

| dbes-deploy command | Effect | Exact success stdout (LF terminated) |
|---|---|---|
| admit | Exact compressed/expanded identity, no namespace mutation | ADMITTED + space + compressed SHA-256 |
| stage | Exclusive creation, exact verification, files and directories fsynced, parent fsynced | STAGED + space + stage name |
| publish | Verify stage, resync files/directories, identity/no-replace rename, check final identity, fsync parent | PUBLISHED + space + final name |
| inspect | Read-only exact check of stage/final, both present or invalid refused | EMPTY or OBSERVED_STAGE/OBSERVED_PUBLISHED + space + corresponding name |
| sync-published | Require stage absent, verify exact final, fsync files/directories and parent, no rename | SYNCED + space + final name |

The tree has 164 files and 42 directories including root. Exact
ownership, type, mode, single link, length, byte SHA-256, nofollow paths,
entry counts, pre/post hash identity and mtime/ctime are checked.
Inspection ignores retained slot; recovery scans all three. Stage
may be retried while a retained incomplete tree exists. Stage/final
operations never delete or overwrite residue. Non-input commands do
not interpret stdin.

`dbes-recovery inventory`: 104-byte output, magic `PZDBI02\0`, three
32-byte little-endian records stage/final/retained: u32 state (0 absent,
1 exact, 2 owned mode-0700 dir unverified including lock conflict,
3 unsafe), u32 zero reserved, u64 dev, u64 inode, u32 raw mode, u32 uid
(in caller namespace). Absent record all zero. Snapshot under parent
lock only; not authenticated state. Retain/restore require stdin
exactly 16 bytes dev+inode then EOF, using observed source identity;
retain moves exact or unverified stage to absent retained; restore
moves only exact retained to absent stage. Final must be absent;
unsafe roots block mutation. Reopen source under exclusive lock,
recheck identity and no-replace rename then fsync parent. Success
RETAINED or RESTORED plus LF. No deletion or overwrite. Retain may
preserve incomplete bytes; restore does not repair or activate.
Guard is identity, not an authorization record or freshness signature.

Both exit 0 for success, 1 refusal/failure, no ordinary failure
acknowledgment (output failure can produce partial acknowledgment).
Failure after namespace mutation is ambiguous: inventory first,
do not infer rollback from exit. Exact published tree can be resynced.
No outer input/filesystem wall-clock timeout, physical power-loss
durability guarantee, malicious same-UID namespace guarantee, signed
activation or production delegation. Older RC1/RC2 managers not updated.
