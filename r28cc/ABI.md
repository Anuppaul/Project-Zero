# dbes-receipt-verify ABI

Linux x86-64, static literal executable. Invocation:

    dbes-receipt-verify SELECTOR OBSERVED_SUPERVISOR_EXIT < receipt

Exact selectors (case-sensitive): build-v2, inspect, authority-snapshot, lab-as2m, lab-fsize512k, lab-nofile128, lab-timeout. Exact exit argument: 0, 10, or 11. The caller supplies the observed supervisor exit, not a value inferred from the receipt. FD0 must be a regular file. Reads bounded bytes at offset zero with pread (not current file position), then checks immediate EOF. Short reads fail closed. No stdout/stderr, payload execution, installation, mutation or network interaction.

Exit 0: receipt structurally and semantically matches the supplied selector and exit; this includes valid negative supervisor outcomes.
Exit 1: incorrect arguments or nonregular source.
Exit 2: invalid receipt, size/framing, digest, pin, wait/outcome invariant or selector/exit mismatch.
Exit 3: syscall or SHA primitive failure.

Checks exact PZRSUP01 version/header, full size, payload/capture bounds, fixed deadline, frozen guard digest, both hashes, terminal Linux wait status (normal low byte zero; signal 1–64 with optional core bit), unsigned elapsed/deadline relation and all four outcome invariants. For success inspect and authority-snapshot require 80 and 712 bytes respectively; build payload is size-checked, not an ELF semantic inspection. Negative receipts contain zero payload.

The verifier independently implements the receipt semantics but reuses the pinned SHA-256 machine-code primitive, not a different cryptographic implementation. Receipt hashes are unkeyed. It cannot authenticate the producer, prove an externally supplied exit status, establish resource execution evidence from a forged receipt, or guarantee atomic publication. Caller must obtain the real supervisor exit independently and use an owner-controlled stable regular file.
