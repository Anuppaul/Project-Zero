# R28-AQ guarded recovery outcome ABI

`recovery-outcome.elf name token` has R28-AP exact name and token
grammar, explicit readable FD4 bundle and FD5 independent authority
directories, fresh exclusive nonblocking inode-scoped leases, and
the same guarded recovery admission/sync/recheck sequence.

New stdout contract: FD1 must admit as blocking writable pipe/FIFO
(O_WRONLY or O_RDWR, not O_PATH or O_NONBLOCK). No regular file,
device or socket. No stdin; unrelated descriptors closed. Before
acquiring leases or performing syncs, validate canonical arguments,
both authorities, output shape, and set SIGPIPE ignored. If these
checks fail there is no receipt (1 usage, or 3 signal setup I/O).
Once report-ready, normal exit paths emit one fixed-size record
including refused/uncertain cases. A busy result may hold only the
first acquired lease; any acquired leases remain through output.
A fatal signal/crash may leave no record or occur after the write
but before exit; lack of a matching process status is unknown.

## PZWOUT01 little-endian record (208 bytes)

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | ASCII PZWOUT01 |
| 8 | 4 | version 1 |
| 12 | 4 | record size 208 |
| 16 | 4 | operation status (0, 3, 8, 9, 12, 13) |
| 20 | 4 | exact token admitted, 0 or 1 |
| 24 | 4 | attempted sync count, 0..4 |
| 28 | 4 | completed sync count, 0..4 |
| 32 | 4 | post-sync checked count, 0..4 |
| 36 | 4 | complete final exact reread and recheck, 0 or 1 |
| 40 | 4 | basename length 1..64 |
| 44 | 4 | reserved zero |
| 48 | 8 | bundle directory device |
| 56 | 8 | bundle directory inode |
| 64 | 8 | authority directory device |
| 72 | 8 | authority directory inode |
| 80 | 64 | canonical basename, zero padded |
| 144 | 32 | supplied input PZWPLAN1 token, decoded binary |
| 176 | 32 | SHA-256 of bytes 0..175 |

Counts are ordered prefixes: journal file, authority directory, bundle
file, bundle directory. Attempted increments immediately before issuing
the syscall (a denied syscall is an attempt); completed increments
only on return zero; checked increments only after complete evidence
revalidation. The final bit means complete exact reread and final checks,
not just four successful syscalls. Status 0 requires admitted=1,
attempted=completed=checked=4, final=1. Status 8 has admitted=1,
attempted>=1, completed<=attempted, checked<=completed, final=0;
either a failed sync (completed=checked=attempted-1), failed recheck
(completed=attempted, checked=attempted-1), or terminal failure after
all four checked. Status 3/9/12/13 have all five progress fields zero.
The supplied token is recorded even when rejected; it is not a freshly
admitted token unless the admission bit is 1.

## Delivery

One direct 208-byte write, no output retry or trailing bytes. Successful
write returns the same operation status as stored in the record. Failure
or nonexact count, including EPIPE, returns **14**, distinct from the
underlying operation result; no replacement result is emitted. Output
preflight cannot prove there is a live consumer, and a reader may vanish
after syncs. Full pipe can block while exclusive leases remain held.
Require exact 208 bytes, EOF for a dedicated stream, supported grammar,
SHA-256 match, expected name/token/authority identities and matching
process exit status. A missing/truncated record or crash is unknown,
never evidence that no sync occurred. Synchronous filesystem calls and
blocking writes have no hard time bound.

Unkeyed receipt digest detects accidental corruption, does not establish
authenticity, freshness, one-time execution, physical durability or
independently witnessed operation. Same-state explicit retries can yield
identical bytes. Prior R28-AP advisory and uncooperative-writer limitations
remain. Never auto-delete or reconstruct missing evidence.
