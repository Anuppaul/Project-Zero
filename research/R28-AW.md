# R28-AW — Native guarded stored-envelope resync

[Candidate](../r28aw/README.md) · [ABI](../r28aw/ABI.md) ·
[Native tests](../r28aw/tests.txt) · [Actual private Xorg](../r28aw/xorg.txt) ·
[Installed native author](../r28aw/author.txt) · [Verification](../r28aw/verify.txt).

New 6,405-byte literal static Linux x86-64 ELF SHA-256
`17236e4c00fb17fa7048d4cf1ac1b07639219ca8564cbb7f5b9d371540929580`.
Fresh independent R28-AV admission with explicit expected envelope
body SHA-256 and canonical unsigned 64-bit stored dev/ino.
Both expected identities and digest enforced before any fsync.
Held regular file fsync then held storage directory fsync; after
each, exact reread and held/named metadata/all three authority
checks. No replacement, repair, cleanup or new recovery action.
Canonical completed sync counters and nested consistency report;
exit 10 for verified historical non-success, not sync failure.
Exit 8 uncertainty; exit 14 final report failure.

| Evidence | Groups |
|---|---:|
| Native guard/resync/fault/race | 22 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 32 |

Actual R28-AU prelink failure leaves absent evidence; postlink file
and directory sync failure preserves exact evidence independently
inspected and resynced. All 619 baseline corruption positions and
619 truncations refused before sync. Actual ordered fsync barriers,
both sync and both post-sync read errors, all explicit directory
authority changes, data/metadata/name mutations, SIGKILL and
guarded retry, final report write failure. No target lookup or
mutation. No compiler/assembler or interpreter in runtime.

No proof of original publication, caller expectation provenance,
atomic snapshot, mandatory exclusion, hard I/O deadline, or physical
power-loss durability. Frozen releases and 2,993 acceptance baseline
unchanged; physical, hosted, accessibility and production gates open.

Next candidate: R28-AX native stored-envelope resync outcome reporting
with explicit attempted/completed/checked stage evidence for failures
and successful resync, without altering original stored envelope or
claiming authenticated provenance.
