# R28-AV — Independent native stored-envelope inspection

Bounded cloud candidate: 5,829-byte literal static Linux x86-64 ELF.
Independent R28-AT admission from an explicitly named stored file.
No-follow preflight, owner-only regular file and single link,
bounded read-only O_NOATIME open, two exact independent preads,
held/named metadata rechecks and exact byte comparison. Reports
observed stored basename/device/inode/size and nested canonical
envelope verification. No source recovery, sync or repair.

27 candidate groups: 17 native inspection/fault/race groups, four
actual private Xorg workflows, six installed native author groups.
Actual publisher output retained byte-for-byte, timestamps preserved
on tested filesystem, concurrent mutations at both reads and before
open refused. No compiler/assembler or interpreter in runtime.

No authenticated provenance, proof of original inode or past sync
completion, atomic snapshot, mandatory exclusion, or physical
durability certification. No path or O_NOATIME fallback.
See [ABI](ABI.md). Run ./r28av/verify.sh in the private lab;
--new-only skips frozen chain, --require-external returns 3 after
bounded verification.
