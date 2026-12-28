# R28-CE: Direct-machine-code native atomic receipt publication

New 3,990-byte literal static x86-64 atomic receipt publisher; exact pinned CC verifier flow followed by publication of the same verified buffer using explicit owner-private FD3, exclusive mode-0600 stage, file fsync, exact reread, stage identity, renameat2 NOREPLACE and directory fsync. 39 actual isolated case groups: seven genuine receipts, seven collisions, 12 malformed/mismatched, four destination refusals, three kernel FSIZE failure/cleanup recoveries, six concurrent races with one exact winner. Frozen CC accepts genuine published bytes; authority unchanged, fresh/strict replay. No power-loss, postcommit fsync failure, uncertain cleanup, hostile same-UID containment or production acceptance.

- [ABI](../r28ce/ABI.md)
- [Scope and replay](../r28ce/README.md)
- [Literal executable](../r28ce/dbes-receipt-publish)
- [Observation](../r28ce/observation.json)
- [Verification](../r28ce/verify.txt)

Next: native integrated supervised invocation and atomic receipt publication with actual observed exit binding. Production NOT_ACCEPTED.
