# R28-AN native cooperative lease ABI

- `leased-publisher.elf summary|profile seconds name`: R28-AK publication
  ABI and result codes, plus exclusive leases.
- `leased-recover.elf name`: R28-AK recovery ABI and result codes, plus
  exclusive leases.
- `leased-inventory.elf`: R28-AM consolidated report ABI, plus shared
  leases and snapshot label `leased-observed-stable` instead of
  `observed-stable`.

All require distinct, effective-UID-owned readable FD4/FD5 directory
authorities, not group/other writable, as in the prior candidates. The
lease protocol is per directory inode, not per basename/pair: overlapping
operations conflict when either is exclusive even if roles swap or names
differ. Separate domains can proceed concurrently.

After initial directory admission, close unrelated descriptors; independently
open dot relative to FD4 then FD5 via O_RDONLY|O_DIRECTORY|O_CLOEXEC.
Verify held device/inode and directory shape/owner against pinned authority;
flock(LOCK_EX|LOCK_NB) for publisher/recovery or LOCK_SH|LOCK_NB for inventory.
No directory pathname lookup, no lockfile, no flock on borrowed FDs,
no explicit LOCK_UN. After both locks, reverify both directory authorities.
Acquire before workflow or filesystem mutation; keep private descriptors
through all checks, child waits, sync and final report output.
Nonblocking acquisition makes swapped roles fail rather than deadlock.
If either lock is contended, exit **12** with no workflow started and no
output/mutation; all acquired private descriptors close on exit. Other
open/identity/flock failure after initial authority returns 3.
No fairness/starvation guarantee or waiting retry loop; caller may retry.

Private lease descriptors close in children before application execution,
also O_CLOEXEC. Kernel open-file-description flock releases when final
reference closes; SIGKILL during active producer, recovery sync, inventory
scan tested. No hard upper time bound on synchronous filesystem calls or
on scheduling a just-forked child to drop its references; no claim of
immediate release before all inherited references close.
A directory rename does not change held inode authority. No guarantees on
remote/unsupported filesystem locking implementations; no fallback.

Advisory locks exclude only cooperating operations using this protocol
(or equivalent flock). Prior unleased tools, arbitrary direct writes,
hostile same-UID processes, and other lock namespaces can ignore them.
Inventory keeps all original R28-AM repeated observation and fail-closed
uncertainty checks. It is not an atomic snapshot against uncooperative
writers. No actual power loss, physical desktop, hosted model,
accessibility or production acceptance promotion.
