# R28-AT independent envelope admission ABI

`envelope-verify.elf name token raw-wait-status`: exact R28-AQ
canonical basename, lowercase 64-hex token, canonical unsigned
decimal raw Linux wait status 0..65535 (no leading zero except 0).
FD0 blocking readable pipe/FIFO or regular file, FD1 blocking
writable pipe/FIFO; FD4 and FD5 distinct readable directory
authorities with prior owner and permission checks. Read to EOF
with 849-byte cap (one byte beyond maximum valid length).
No recovery invocation, target file lookup, sync, flock, or fork.

Require exact [R28-AS envelope ABI](../r28as/ABI.md): total 336+J
bytes; header 96, receipt 208, J in 1..512. Compare outer SHA-256
over preceding bytes, exact pinned R28-AQ and R28-AR image hashes,
inner PZWOUT01 syntax, digest and complete phase semantics.
Recovery raw status equals receipt status shifted left 8; verifier
raw status is 0 for recovery success, 2560 for supported non-success.
Reconstruct canonical R28-AR JSON from inner receipt; compare exact
bytes, length and newline. Compare expected name, token, held
directory identities, and externally observed supervisor raw status,
which must equal the admitted verifier raw status.

Only after admission, output one canonical line with fields
`verification` (envelope-consistent), `supervisor_wait_status`,
`recovery_wait_status`, `verifier_wait_status`,
`envelope_body_sha256` (lowercase hex), and `outcome` (exact nested
canonical verification object). No output for earlier refusal.

| Exit | Meaning |
|---:|---|
| 0 | Consistent successful recovery envelope |
| 10 | Consistent non-success recovery envelope |
| 1 | Invalid invocation or descriptor authority/shape |
| 3 | I/O failure |
| 9 | Malformed or internally inconsistent envelope |
| 13 | External expectation mismatch |

Require matching exit and complete report: an output failure may
expose a prefix. No signature, authentication of supplied raw status,
atomic current-state snapshot or durable publication. Unkeyed
digests can be recomputed by a producer; consistency is not proof
of provenance. Directory authority is compared by held identity;
renames preserve that identity. No target cleanup or physical
durability certification.
