# R28-CC: Direct-machine-code independent native outcome receipt verifier

New 2,936-byte literal static x86-64 independent PZRSUP01 receipt verifier; bounded regular-file pread, exact framing, frozen guard pin, shared pinned SHA primitive, strict terminal wait-status grammar and all four outcome invariants bound to caller-observed selector/exit. 112 actual native verifier invocations: 16 genuine supervisor receipts, 32 actual-receipt mismatch refusals, 16 valid synthetic branches, 43 malformed synthetic refusals, five admission refusals. Four exact rebuild/inspect recoveries, unchanged authority, fresh replay, strict exit 3. Synthetic outcome 3 and late-reap semantics do not qualify actual supervisor branches. No receipt authenticity or production acceptance.

- [ABI](../r28cc/ABI.md)
- [Literal executable](../r28cc/dbes-receipt-verify)
- [Scope and replay](../r28cc/README.md)
- [Observation](../r28cc/observation.json)
- [Verification](../r28cc/verify.txt)

Next: qualify actual remaining supervisor failure branches and CPU-exhaustion behavior without altering the frozen release. Production NOT_ACCEPTED.
