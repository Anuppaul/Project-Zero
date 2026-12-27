# R28-AX — Native stored-envelope resync outcome reporting

[Candidate](../r28ax/README.md) · [ABI](../r28ax/ABI.md) ·
[Native tests](../r28ax/tests.txt) · [Actual private Xorg](../r28ax/xorg.txt) ·
[Installed native author](../r28ax/author.txt) · [Verification](../r28ax/verify.txt).

New 6,085-byte literal static Linux x86-64 ELF SHA-256
`c11372951a442b0839cf4ba99774b2e0e64c6a3d43a2cdf5eefca2fea5481c7c`.
Retains R28-AW independent guarded resync and emits fixed 336-byte
PZRSOUT1 receipt including actual admission, sync attempts,
successful returns and checks, operation status, original expected
historical supervisor raw status, original and stored basenames,
expected token/body SHA-256 and stored device/inode, observed three
directory identities and SHA-256 of first 304 bytes. Refusals
describe expectations, not admission. Exit 14 distinct from
operation result if receipt cannot be delivered.

| Evidence | Groups |
|---|---:|
| Native phase/fault/race/receipt | 24 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 34 |

Independent exact-byte record oracle, all 619 corruption positions
and 619 truncations produce zero-stage invalid evidence records.
Actual prior publisher uncertainty, both ordered sync boundaries,
both sync denial and both post-sync read failures, pre-sync and
post-sync mutations with exact counters, actual SIGKILL at both
syncs and after whole receipt before exit, actual closed pipe and
invalid sink refusal. Actual busy and final Xorg stored resync
outcomes separately reported. No compiler/assembler or interpreter.
No new recovery, modification, replacement or automatic cleanup.

Complete receipt is not proof of normal exit or authenticated
provenance. No persisted receipt log, atomic snapshot, original
publishing event proof or physical durability. Frozen releases
and 2,993 acceptance baseline unchanged; physical, hosted,
accessibility and production gates remain open.

Next candidate: R28-AY independent native resync-outcome verifier,
checking exact framing/digest, phase grammar, expected context and
externally observed actual resync raw wait status.
