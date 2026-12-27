# R28-BD guarded stored resync ABI

`stored-supervised-resync.elf name token historical-raw-status stored-name body-sha256 device inode supervisor-raw-status publication-name supervised-body-sha256 publication-device publication-inode`

R28-BC descriptor and canonical context constraints, plus canonical
lowercase 64-hex supervised body digest and unsigned decimal publication
device/inode. FD1 blocking writable pipe; FD4/5/6/7 distinct readable
owner directories without group/other write. Input ignored.
No path fallback. R28-BC shape, selected metadata, no-follow/no-atime/
nonblocking open and independent nested R28-BA validation; pin expected
publication identity before open and compare independently validated
outer digest. Two exact bounded reads with all authorities checked.
Fsync held admitted file then held FD7 directory, each followed by
full held/named selected metadata, all four directory guards and exact
bounded reread. No automatic cleanup, target access or mutation.

Complete canonical newline JSON: resync (stored-supervised-resynced),
sync_attempted, sync_completed, sync_checked (all 2), stored_name,
stored_device, stored_inode, stored_bytes, envelope (exact R28-BA object).

| Exit | Meaning |
|---:|---|
| 0 | Checked syncs and consistent successful historical outcome |
| 10 | Checked syncs and consistent non-success historical outcome |
| 1 | Invalid invocation or initial authority |
| 3 | Pre-sync I/O/setup failure |
| 7 | Initially absent name |
| 8 | Changed observation or uncertainty, including sync/check failure |
| 9 | Invalid initial shape or malformed/inconsistent content |
| 13 | Expected historical or publication context mismatch |
| 14 | Report delivery failed after checked syncs |

Require complete report and matching actual process exit. No assumption
of authenticated history, atomic snapshot, exclusion of same-UID
malicious writers, hard deadline for kernel I/O or physical durability.
O_NOATIME has no fallback; ordinary special-file refusals are not a
hostile-filesystem sandbox (device-node substitution race not isolated).
Local lab filesystem only; no hosted or owner certification.
