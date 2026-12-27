# R28-AX — Native stored-envelope resync outcome reporting

Bounded cloud candidate: 6,085-byte literal static Linux x86-64 ELF.
Same independent guarded R28-AW resync admission and ordered sync
checks, now emitting a fixed 336-byte PZRSOUT1 outcome record for
normal admitted pre-sync refusal, uncertainty or completion.
Attempted/completed/checked counters reflect actual execution
boundaries; original caller digest, names, historical wait status,
expected stored identity and three directory identities bound by
SHA-256. No evidence file changes, new recovery, or automatic cleanup.

34 candidate groups: 24 native phase/fault/race/receipt groups, four
actual private Xorg workflows, six installed native author groups.
Actual both sync errors, both post-sync read errors, mutation,
SIGKILL before/after receipt, closed pipe and invalid sinks.
No compiler/assembler or interpreter at runtime.

No authenticated provenance, independent proof of caller expectations,
physical durability or persistent receipt log. Full receipt plus
actual process exit is required. See [ABI](ABI.md).
Run ./r28ax/verify.sh in private lab; --new-only skips frozen chain,
--require-external returns 3 after bounded verification.
