# R28-AS — Sealed native recovery supervision

Bounded cloud candidate: 18,437-byte literal static Linux x86-64 ELF.
Embeds the exact unchanged R28-AQ recovery-outcome and R28-AR
outcome-verify executables, seals both in private memfds before
recovery, launches them by execveat, obtains actual owned-child
wait4 status and exact bounded receipt, seals receipt into verifier
stdin, then admits only matching verifier result and actual status.
No caller-supplied process status, arbitrary image or path fallback.

One PZWSUP01 envelope carries both actual raw wait statuses, exact
208-byte PZWOUT01 receipt, exact independent JSON, both embedded
image SHA-256 identities and SHA-256 body commitment. Exit 0 is
verified success; 10 verified non-success. Other statuses mean no
admitted outcome delivery; missing output does not prove no recovery.

36 candidate groups: 26 supervision/fault/race/sink groups, four
actual private Xorg workflows, six installed native author groups.
Actual kernel barriers for sealed execveat, three memfd seal sets,
sync, verifier read, fork, post-receipt child exit and final splice;
deadline, SIGINT/SIGTERM, parent-death kill, closed/full pipes tested.
Independent byte oracle verifies complete envelope.

No compiler/assembler or interpreter in runtime. Parent does not
hold recovery leases itself: exact R28-AQ holds them through receipt
write; verifier/publication are historical consistency operations.
No exclusion of uncooperative writers, signature, durable log,
physical durability, hosted/accessibility or production acceptance.

Run `./r28as/verify.sh` (private namespaces, native memfd/execveat,
seccomp notifications, Xorg, earlier lab dependencies required).
`--new-only` skips frozen chain; `--require-external` returns 3
after lab verification. See [ABI](ABI.md).
