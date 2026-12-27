# R28-AK — Independent expected-proof journal and native recovery handoff

Bounded cloud candidate. R28-AJ required an independent expected proof;
this candidate commits a durable, separately granted proof journal before
publishing the corresponding same-session bundle. No proof is obtained
from the suspect bundle itself. The original R28-AI and R28-AJ executables,
release artifacts, and acceptance baseline are unchanged.

| Literal native static ELF | Bytes |
|---|---:|
| authority-publisher.elf | 27,269 |
| authority-recover.elf | 7,557 |
| Total | 34,826 |

Two explicitly granted, different directory identities (FD4 bundle, FD5
proof) with owner-only file publication. A fixed 232-byte journal binds the
destination directory device/inode, canonical name and recomputed
PZWRPL01 proof. Sync the journal inode and directory before any bundle link.
Recovery opens and validates the independent journal first, verifies the
bundle against it, synchronizes both, rereads and checks both identities.
No create/overwrite/delete by recovery. No automatic orphan deletion or
missing bundle reconstruction. Separate authority is a caller trust decision;
the journal is unkeyed and same-UID hostile writers remain outside the
security boundary.

56 candidate groups: 42 dual-authority/recovery/fault/corruption/race,
4 actual private Xorg workflows, 10 installed native-author groups.
Real syscall denials and crashes at both link/sync boundaries, concurrent
no-replace winner, alternate internally valid bundle substitution, every
authority record byte mutated, and actual seccomp-notification authority
replacement/content races. Both selectors at 3,120/3,121 rows.

Run `./r28ak/verify.sh`; requires existing lab dependencies, private
namespace, Xorg, seccomp notification. `--new-only` skips frozen chain;
`--require-external` fails closed with 3 after laboratory verification.
See [ABI](ABI.md). Literal instruction layout and frozen SDK components;
Python only external layout and verification. No external gate promoted.
