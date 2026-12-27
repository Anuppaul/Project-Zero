# R28-AW — Native guarded stored-envelope resync

Bounded cloud candidate: 6,405-byte literal static Linux x86-64 ELF.
Fresh R28-AV independent admission plus explicit expected envelope
body SHA-256, stored device and inode; refuse mismatch before any
fsync. Two ordered fsync calls on the admitted held file and held
storage directory, each followed by exact byte reread, held/named
metadata and all three directory authority checks. No evidence
replacement, repair, cleanup or target recovery.

32 candidate groups: 22 native guard/resync/fault/race groups, four
actual private Xorg workflows, six installed native author groups.
Actual R28-AU post-link sync uncertainty independently inspected
and resynced. Failed sync, reread, mutation, SIGKILL and report
failure tested. No compiler or assembler; no interpreter at runtime.

No authenticated origin, mandatory concurrent exclusion, hard I/O
deadline, proof of original publishing event, or physical durability.
See [ABI](ABI.md). Run ./r28aw/verify.sh in private lab;
--new-only skips frozen chain, --require-external returns 3 after
bounded verification.
