# Native SDK application resource and lifecycle ABI v1

Linux x86-64 SysV, 4096-byte pages, RX components, alignment 16. Resource
records are user-owned, single-owner, nonconcurrent, stable, writable and
outside the resources they describe. Do not copy, forge, externally close,
unmap or otherwise mutate a live record. Negative returns are signed Linux
errno values; no process-global errno. Registers preserved per SysV.

| ID | Native entry | Contract |
|---|---|---|
| 110 | `i64 region_acquire(Region *r, u64 n)` | Region is two u64 fields {address, requested length}. Initialize {0,0}. Allocate 1..1048576 bytes, anonymous private RW/NX, zero-initialized; return 0 and populate on success. Null or invalid size -EINVAL; nonempty slot -EBUSY; syscall failure leaves record unchanged. Linux automatic nonzero mapping address assumed. |
| 111 | `i64 region_release(Region *r)` | {0,0} is idempotent no-op. Reject null, incomplete/invalid length, misalignment, overflow; otherwise munmap exact owned address/length. Clear both fields only on success; failure retains ownership evidence. |
| 112 | `i64 fd_acquire(i32 *slot, i32 borrowed_fd)` | Initialize slot -1. Duplicate an existing FD with F_DUPFD_CLOEXEC, minimum 3. Return 0 and store duplicate on success. Negative borrowed FD -EBADF, null -EINVAL, occupied slot -EBUSY; syscall failure leaves slot unchanged. Duplicate shares the underlying open-file description and offset, but has its own descriptor lifetime. |
| 113 | `i64 fd_release(i32 *slot)` | -1 is idempotent no-op. Reject null or slot values below 3 other than -1. Clear to -1 before one close syscall; return raw result. Linux may release the descriptor despite close error, so never retry or restore the old number; EBADF also clears. Borrowed descriptor remains untouched. |
| 114 | `i32 lifecycle(u32 state, u32 event, u32 owned_mask)` | Pure validated transition below; returns new state or -EINVAL/-EBUSY. No hidden state or resource side effects. |

State: 0 READY, 1 RUNNING, 2 DRAINING, 3 CLOSED.
Event: 0 START, 1 STOP, 2 FINISH.
Ownership mask: bit 0 region, bit 1 owned FD; only 0..3 valid.

| Event | Allowed input | Result |
|---|---|---|
| START | READY, mask 0 | RUNNING |
| STOP | READY/RUNNING/DRAINING, any valid mask | DRAINING (idempotent) |
| FINISH | DRAINING/CLOSED, mask 0 | CLOSED (idempotent) |

START in READY with nonzero mask and FINISH in DRAINING/CLOSED with nonzero
mask return -EBUSY. Invalid enum or other transition returns -EINVAL.
Application owner derives mask from actual owned records, stops new work in
DRAINING, and explicitly releases resources before FINISH. This is not a
scheduler, mutex, process manager, global authority, or automatic garbage
collector. Numeric checks do not authenticate record addresses or guarantee
pointer safety. An external close or unmap is a caller contract violation.
No cross-thread/fork ownership transfer, file durability or arbitrary hostile
input pointer promise. Kernel exit reclamation is not graceful cleanup.

## Text Summary application

No arguments. Borrow stdin, acquire anonymous memory for 65537 bytes and an
owned duplicate of stdin; read at most 65536 bytes plus one overflow check.
Strictly validate UTF-8, count Unicode scalars and LF bytes (not logical
lines), and emit exactly 24 little-endian bytes: three u64 values (byte
count, scalar count, LF count). Empty input yields three zeros. Embedded
NUL is valid. No implicit file creation or application output on errors
except possible partial writes after successful cleanup.

Lifecycle starts before acquisition, stops on every acquisition/read/validity
result, releases descriptor then region even after partial acquisition, derives
remaining ownership and requires FINISH before emitting success.
Exit 0 success, 1 usage, 2 oversized, 3 I/O or acquisition, 4 malformed UTF-8,
5 lifecycle or cleanup failure (takes precedence). Ignore SIGPIPE and report
write error. No promise of graceful cleanup if killed, and blocking stdin
can wait indefinitely. Linux reclaims process resources on exit.
