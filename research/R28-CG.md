# R28-CG: Direct-machine-code owner-controlled stale receipt recovery

New 1,255-byte literal native quarantine and 3,967-byte final confirmation executables; explicit owner-quiescent acknowledgment, FD0/read-only inode and FD3 private directory binding, fixed no-replace archive names, file/directory fsync, final same-buffer resync with known-exit 0 versus unknown-exit 8 (unbound). 39 actual isolated groups including narrow test-only seccomp EIO on integrated publisher directory fsync (exit26 success/negative receipts), actual capture unlink EIO (exit34), frozen publisher SIGXFSZ 100-byte stage, preserved quarantine and exact retries, resync/identity/collision refusals. Frozen components unchanged, fresh/strict replay, no live-writer enforcement, hardware power-loss or production acceptance.

- [ABI and owner restrictions](../r28cg/ABI.md)
- [Scope and replay](../r28cg/README.md)
- [Literal quarantine executable](../r28cg/dbes-receipt-quarantine)
- [Literal final confirmation executable](../r28cg/dbes-receipt-confirm)
- [Observation](../r28cg/observation.json)
- [Verification](../r28cg/verify.txt)

Next: native cooperative writer/recovery lease enforcement and qualification without modifying the frozen components. Production NOT_ACCEPTED.
