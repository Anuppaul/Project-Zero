# R28-AP — Native guarded plan-token recovery

Bounded cloud candidate: 8,709-byte literal static Linux x86-64 ELF.
The executor accepts one R28-AO PZWPLAN1 retry-resync intent token and
basename, acquires fresh exclusive cooperative leases on both explicit
directories, independently admits the full journal and bundle, computes
and compares the exact 504-byte intent commitment, then performs the
ordered four-sync sequence. No subprocess, interpreter, compiler,
assembler, target write, create, replace, unlink or auto-cleanup.

31 candidate groups: 21 guarded admission/fault/race/boundary groups,
four actual private Xorg workflows, six installed native author groups.
Real seccomp notifications observe all four fsync descriptors and
mutation at every sync boundary. Invalid/stale-token cases exercise
fatal fsync-denial guards to prove no fsync reached. Same-byte inode
replacement, metadata changes, invalid independent evidence, missing
targets, crash release and exact byte preservation tested. Native
author request rebuilds, validates and saves exact literal ELF.

Run `./r28ap/verify.sh` (private namespace, kernel flock and seccomp
notification, Xorg and installed lab dependencies required);
`--new-only` skips frozen replay and `--require-external` returns 3
after lab verification. See [ABI](ABI.md).

Unkeyed observation token, not a secret, signature or one-time nonce.
Successful unchanged pairs may explicitly retry with the same token.
Advisory cooperation only; uncooperative writers can race after any check.
No physical durability, hosted, accessibility or production promotion.
