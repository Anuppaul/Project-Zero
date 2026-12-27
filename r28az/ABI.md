# R28-AZ supervised resync ABI

`supervised-resync.elf name token historical-raw-status stored-name body-sha256 device inode seconds`

R28-AY canonical context arguments (except resync raw status, which is
observed internally); seconds 1..3600 canonical decimal. FD4/5/6 distinct
readable owner-controlled directory authorities; FD1 blocking writable
pipe. No stdin, external executable paths or environment dependencies.
No caller OFD flag modification. Close unrelated descriptors and use
CLOEXEC private allocations.

Both pinned native ELFs placed into anonymous memfds and sealed mask 15
before any child. Producer receives original context, verifier receives
same context plus exact decimal actual owned-child wait4 raw status.
Capture exact 336-byte producer record plus EOF and supported normal
exit (0,3,7,8,9,10,13). Seal captured receipt, rewind, pass to verifier as
FD0. Capture nonempty <=1024-byte newline-terminated verifier line and
EOF; actual verifier exit 0 for producer 0, otherwise 10. Recheck all
three original directory identities and safety before final report.

## PZRSSUP1

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | PZRSSUP1 |
| 8 | 4 | version 1 |
| 12 | 4 | header size 96 |
| 16 | 4 | actual producer raw wait status |
| 20 | 4 | actual verifier raw wait status |
| 24 | 4 | receipt size 336 |
| 28 | 4 | canonical verifier JSON length J (1..1024) |
| 32 | 32 | pinned producer SHA-256 |
| 64 | 32 | pinned verifier SHA-256 |
| 96 | 336 | exact PZRSOUT1 receipt |
| 432 | J | verifier JSON including newline |
| 432+J | 32 | SHA-256 of preceding bytes |

Total 464+J bytes, at most 1488. Producer pin
`c11372951a442b0839cf4ba99774b2e0e64c6a3d43a2cdf5eefca2fea5481c7c`;
verifier pin `90fa174fedd09056b097d2b5a4dc62747a472818b7faa977b351ae0b4be2a703`.

Exit 0 complete verified success, 10 complete verified non-success
(including refusals); 1 malformed invocation or initial authorities;
3 internal/setup/cleanup failure; 4 deadline; 5 absent/oversized or
unsupported producer outcome; 6 verifier or final authority mismatch;
14 output delivery failure; 130/143 cancellation.

Absolute monotonic deadline, signalfd, nonblocking private capture and
owned-child wait4; parent-death SIGKILL guard and bounded cleanup
attempt. Stage complete envelope through private pipe, use bounded
nonblocking splice and poll to retain caller output flags. Deadline
does not guarantee interruption of uninterruptible kernel I/O or
successful cleanup if kernel operations fail. Partial/full output
without matching supervisor exit is not reliable completion.

As with prior resync, no recovery retry, target mutation or recovery
lease spanning verifier/output; historical consistency only. Caller
historical wait status/expected context not independently authenticated.
Unkeyed hashes do not prove provenance or physical durability; no
hostile same-UID isolation. External independent envelope inspection,
physical owner and hosted acceptance still pending.
