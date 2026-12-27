# R28-BC stored inspection ABI

`stored-supervised-resync-inspect.elf name token historical-raw-status stored-name body-sha256 device inode supervisor-raw-status publication-name`

R28-BA canonical historical context, FD1 blocking writable pipe and
FD4/5/6 distinct readable owner directories without group/other write.
FD7 fourth distinct directory with same authority constraints and
publication-name canonical 1..64 ASCII basename. Inherited stdin
ignored/closed; no other descriptors retained. No path fallback.

No-follow named stat under FD7; absence distinguished. Exact regular
0600, effective UID, storage device, nlink=1, length 465..1488.
Pin dev/ino, nlink, mode, uid/gid, size, atime/mtime/ctime (seconds
and nanoseconds). Open O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_NOATIME|
O_CLOEXEC. Require matching held/named selected metadata and all four
directory identities/permissions. Two exact bounded preads (1489-byte
cap) at offset zero with metadata and authority rechecks; independent
R28-BA full nested content/phase/JSON/context validation between reads.
No sync/repair or target access. Report canonical newline JSON:
inspection (stored-supervised-resync-consistent), stored_name,
stored_device, stored_inode, stored_bytes, envelope (exact R28-BA
object). Device/inode unsigned 64-bit decimal.

| Exit | Meaning |
|---:|---|
| 0 | Consistent stored successful outcome |
| 10 | Consistent stored non-success outcome |
| 1 | Invalid invocation or initial authority |
| 3 | I/O/setup/report failure |
| 7 | Initially absent name |
| 8 | Changed or indeterminate file/directory observations |
| 9 | Invalid initial shape or malformed/inconsistent content |
| 13 | External historical context mismatch |

No claim of atomic snapshot or exclusion of a malicious writer.
Require complete output and matching actual process exit. A
same-byte replacement before inspection can be admitted with its new
observed identity, not evidence of the original publisher inode.
No authenticated caller wait or persisted publisher status. No hard
deadline for blocking kernel I/O. O_NOATIME has no fallback; ordinary
initial special-file refusals and no-follow/nonblocking open are not
a hostile-filesystem sandbox (device-node substitution race is not
isolated). Local lab filesystem qualified only. No physical durability,
hosted or owner certification.
