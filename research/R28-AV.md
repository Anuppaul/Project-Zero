# R28-AV — Independent native stored-envelope inspection

[Candidate](../r28av/README.md) · [ABI](../r28av/ABI.md) ·
[Native tests](../r28av/tests.txt) · [Actual private Xorg](../r28av/xorg.txt) ·
[Installed native author](../r28av/author.txt) · [Verification](../r28av/verify.txt).

New 5,829-byte literal static Linux x86-64 ELF SHA-256
`f17fbd7e24b3f3c31fd94810f9d288f39bd7317e5cb14a3c057d0861bd45b70d`.
Independent R28-AT admission on stored envelope under explicit
third directory authority, no-follow regular owner-only file with
one link, bounded O_NOATIME open, two exact preads, before/after
held/named dev/ino, mode, owner, group, nlink, size and timestamp
checks, and final original recovery/storage authority checks.
Canonical JSON reports observed stored name, dev/ino, byte length
and nested independent envelope consistency.

| Evidence | Groups |
|---|---:|
| Independent inspection/fault/race | 17 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 27 |

Actual R28-AU publisher output read without timestamp change in
lab, all 619 baseline corruptions and truncations refused,
rehashed embedded IDs and nested evidence mutations rejected.
Special names refused before open; actual concurrent same-byte
replacement, symlink/FIFO substitution before open, content/mode/
timestamp/link-count/removal mutations at both pread boundaries.
Original recovery authorities rechecked after second read. No
target lookup or recovery, sync, chmod, link, unlink, fork or
exec of another image. Actual busy and final Xorg stored evidence
independently inspected. No compiler/assembler in construction.

No authenticated provenance, proof of past publication/sync or
original publisher inode, atomic snapshot, hostile filesystem
sandbox, or physical durability claim. Frozen releases and 2,993
acceptance baseline unchanged; physical, hosted, accessibility
and production gates remain open.

Next candidate: R28-AW native guarded stored-envelope resync with
explicit expected envelope digest and stored inode identity, fresh
admission and file/directory sync checks, never replacement or
automatic cleanup.
