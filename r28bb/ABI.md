# R28-BB publication ABI

`supervised-resync-publish.elf name token historical-raw-status stored-name body-sha256 device inode supervisor-raw-status publication-name`

R28-BA canonical arguments, FD0 and FD1, FD4/5/6 held historical
authorities. FD7 distinct readable owner directory, not group/other
writable. Publication name 1..64 ASCII alphanumeric first, then
alphanumeric, dot, dash or underscore. Close other descriptors; no
caller OFD flag modifications. No lookup or staging before full
R28-BA independent exact envelope admission.

1. Recheck all four directory identities and permissions; refuse
   existing publication name, including symlink/FIFO/directory.
2. Open anonymous O_TMPFILE O_RDWR|O_CLOEXEC|O_NOATIME under FD7,
   fchmod 0600, verify zero links/size and held device/owner/mode;
   pin inode. Exact bounded write, no short-write retry.
3. Pin write-time atime/mtime/ctime and verify exact held shape,
   metadata and bounded pread plus all four authority checks.
4. fsync anonymous inode and repeat checks; atomic linkat
   AT_EMPTY_PATH without replacement. Link may legitimately change
   ctime; require unchanged atime/mtime and pin new ctime.
5. Compare held and named inode, link count=1, shape, metadata and
   exact reread; sync linked inode and repeat; sync FD7 and repeat.
6. Emit exact canonical R28-BA inspection report only after all
   checks; require complete output and normal publication exit.

| Exit | Meaning |
|---:|---|
| 0 | Published verified successful envelope and completed checks/report |
| 10 | Published verified non-success envelope and completed checks/report |
| 1 | Invalid invocation or initial descriptor/authority |
| 3 | Prelink I/O or mutation/check failure |
| 7 | Existing or racing output name; no replacement |
| 8 | Postlink uncertainty; preserve remaining evidence |
| 9 | Malformed or internally inconsistent envelope |
| 13 | External context mismatch before staging |
| 14 | Final report delivery failure after publication checks |

No unlink, rename, retry, recovery, external executable path or
interpreter. Even a complete report followed by SIGKILL is not
normal completion. A failed publication may leave a linked complete
file; do not infer durable success from presence. No hard deadline
for blocking I/O. Rechecks detect observed changes rather than
uncooperative exclusion/atomic snapshot. Link failure semantics
qualified only on local lab filesystem. O_TMPFILE/O_NOATIME and
AT_EMPTY_PATH require suitable kernel/filesystem/authority; no
fallback or privilege bypass. Historical context and supplied wait
status remain unauthenticated. No physical durability, hostile
same-UID security, hosted or owner certification claim.
