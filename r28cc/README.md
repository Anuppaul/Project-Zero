# R28-CC — Independent direct-machine-code outcome receipt verifier

New 2,936-byte static literal Linux x86-64 verifier. No compiler, assembler, interpreter, dynamic loader or external executable in the delivered verification path. Python remains external byte layout and qualification only. The R28-CB supervisor, R28-CA resource guard and frozen release are unchanged. No payload execution.

The verifier independently validates PZRSUP01 exact framing, bounds, identity, two SHA-256 digests, selector, externally observed exit status, terminal wait-status grammar and all four outcome semantics with a bounded regular-file pread. The pinned SHA primitive is shared with CB (not independent cryptography). It rejects nonzero low-byte patterns without a signal, including 0x80 and 0x180; the previous external CB parser was permissive on those artificial patterns. Native CB actual wait4 results are unaffected.

Actual isolated qualification: 16 genuine supervisor receipts (including AS/FSIZE/NOFILE/deadline and four exact build/inspect recoveries), 32 real-receipt selector/exit mismatches, 16 valid synthetic branches/boundaries, 43 invalid synthetic receipts, five admission rejections: 112 native invocations total. Exact authority unchanged and fixture checked. A valid negative receipt returns verifier exit 0, not supervisor success. Synthetic outcome 3 and late-reap race acceptance test the verifier only; those supervisor paths have not been independently forced. No authentication, real-time, whole-tree, CPU exhaustion, physical acceptance, historical full suite rerun or production certification.

Run `./r28cc/verify.sh` to replay against a fresh isolated fixture. Strict external acceptance remains exit 3. See ABI.md, observation.json and verify.txt.
