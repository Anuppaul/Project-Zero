# R28-AS sealed recovery supervision ABI

`supervised-recover.elf name token seconds`: exact R28-AQ canonical
basename and lowercase 64-hex token; decimal seconds 1..3600, no
leading zeros. Explicit readable FD4 bundle and FD5 distinct authority
directories with prior owner/permission checks. FD1 blocking writable
pipe/FIFO, no regular file/socket/device or nonblocking output.
No stdin/cookie/display. Close unrelated descriptors, replace private
process's 0/2/3 with CLOEXEC placeholders before allocating private
fds; no change to borrowed OFD flags. Children receive empty environment,
only explicit directory fds and private stdout (verifier also receipt
stdin). No procfs or executable pathname dependencies.

Stage both pinned exact ELFs into anonymous memfds, require exact writes
and seal mask 15 before any child. Launch recovery via sealed execveat
with name/token only. Obtain at most 209 bytes, require exact 208 plus
EOF and actual owned-child raw wait4 status in supported set. Convert
actual raw status to decimal internally; seal exact captured receipt
and rewind into sealed verifier stdin. Launch exact verifier via
execveat, capture at most 513 bytes and require nonempty <=512 plus EOF,
expected newline, actual verifier raw status 0 for recovery raw zero,
or 2560 for supported nonzero recovery raw status. Recheck original
explicit directory authorities; only then stage complete envelope.

## PZWSUP01 little-endian envelope

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | ASCII PZWSUP01 |
| 8 | 4 | version 1 |
| 12 | 4 | header size 96 |
| 16 | 4 | actual recovery raw wait status |
| 20 | 4 | actual verifier raw wait status |
| 24 | 4 | receipt length 208 |
| 28 | 4 | verifier JSON length J, 1..512 |
| 32 | 32 | SHA-256 of embedded recovery ELF |
| 64 | 32 | SHA-256 of embedded verifier ELF |
| 96 | 208 | exact PZWOUT01 receipt |
| 304 | J | exact canonical verifier JSON, including newline |
| 304+J | 32 | SHA-256 of preceding header and payload |

Total 336+J bytes, at most 848. Pinned recovery SHA-256
`131a0966ea6b2c630a12376034b775350c05efe17222d627355e09004f1f2709`;
pinned verifier SHA-256
`323f3be7cf2fa52d0e21051e71b90cacc1f053270105319c0f932af94a4fa544`.

| Exit | Meaning |
|---:|---|
| 0 | Complete verified successful recovery envelope delivered |
| 10 | Complete verified non-success envelope delivered |
| 1 | Invalid invocation/authority/output shape |
| 3 | Supervisor internal I/O or cleanup failure |
| 4 | Monotonic deadline expired |
| 5 | Recovery child outcome missing/oversized/unsupported raw status |
| 6 | Independent verifier result missing/oversized/unexpected status or final authority mismatch |
| 14 | Final output splice delivery failure |
| 130/143 | SIGINT/SIGTERM cancellation |

Absolute monotonic deadline, signalfd cancellation, nonblocking private
capture, waited-for owned PID, two-second bounded cleanup attempt and
child SIGKILL parent-death guard with parent identity check. No claim
of hard interruption of synchronous kernel operations/uninterruptible
I/O or guaranteed reap if kernel reaping itself fails. Stage one child
at a time; no raw status provided by caller. Publish through private
pipe using bounded nonblocking splice and poll, keeping caller output
flags unchanged. Check deadline/cancellation before and after delivery.
A failure during or after output can expose a prefix or even full
envelope without matching successful supervisor exit; require full
framing, EOF, digest, exact identity, consistent contents and expected
supervisor exit. No automatic retries or cleanup of target evidence.

Recovery child holds exclusive leases only across its own admitted
operation and receipt write, not across subsequent verifier and
supervisor publication. Both outputs describe historical consistency,
not current file state. A child crash, verification error, missing
receipt, timeout or delivery failure is unknown regarding recovery
side effects. No durable or authenticated event log, physical
power-loss certification or hostile same-UID isolation.
