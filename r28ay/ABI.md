# R28-AY verification ABI

`resync-outcome-verify.elf name token historical-raw-status stored-name body-sha256 device inode resync-raw-status`

FD0 blocking readable regular file or pipe, FD1 blocking writable
pipe, FD4/5/6 distinct owner-controlled directory authorities
(read-only, no group/other write). All other descriptors closed.
Exact 336-byte R28-AX PZRSOUT1 and EOF required. Names 1..64 ASCII
alphanumeric first, then alphanumeric, dot, dash or underscore;
digests 64 lowercase hex; decimal unsigned canonical u64 identities,
u16 raw wait statuses. No signs or leading zeros except zero.

Checks magic, version, declared length, SHA-256, name lengths and
zero padding, directory identity distinction, and exact phase grammar:

| Operation status | (admitted, attempted, completed, checked) |
|---|---|
| 0, 10 | (1,2,2,2) |
| 3,7,9,13 | (0,0,0,0) |
| 8 | (0,0,0,0), (1,1,0,0), (1,1,1,0), (1,2,1,1), (1,2,2,1) |

Admitted historical status 0 or 2560; fully successful status 0
requires 0; fully checked non-success status 10 requires 2560.
Admitted stored device must match held FD6 device. All expected
fields and held identities must match, and resync raw wait status
must equal operation status shifted left eight bits. Recheck
directory authority immediately before reporting.

Canonical newline-terminated JSON fields: verification
(resync-outcome-consistent), status, admitted, attempted, completed,
checked, historical_wait_status, resync_wait_status, name,
stored_name, expected_device, expected_inode, token,
envelope_body_sha256, record_body_sha256.

Exit 0 for consistent operation status 0; 10 for any other
consistent operation status (including nonadmitted refusals).
Exit 1 malformed invocation/initial descriptor authority, 3 I/O
or setup failure, 9 malformed receipt, 13 external context mismatch.
No success report on these errors; output write failure may expose
partial bytes. Require complete report and actual verifier exit.

Raw resync wait status is supplied by caller; verifier cannot
authenticate its origin. SHA-256 is unkeyed consistency, not
provenance. No proof of historical sync, current target state,
physical durability, or hostile-caller integrity. No target open,
mutation, recovery, sync or child process. Integrated owned-child
supervision remains a separate next milestone.
