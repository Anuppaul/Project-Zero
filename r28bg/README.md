# R28-BG — Native two-tier recovery workflow

37,381-byte direct literal Linux x86-64 static ELF. Coordinates first-tier
R28-AS sealed recovery, R28-AU guarded publication, R28-AV independent
inspection and R28-BF native second-tier workflow. Native capture of
actual waits, exact admitted bytes and first-tier digest/device/inode
handoff; no intermediate external runtime or new receipt format.
The exact 46,205-byte R28-BF image is supplied on held read-only FD8,
size/SHA-256 checked and copied into sealed memfd before any recovery
child. Three first-tier images embedded and sealed. Two executable
files total 83,586 bytes; split keeps each within existing author wire
limits, no unpinned path fallback. No compiler, assembler or interpreter
in runtime.

30 candidate groups (20 native, four actual private Xorg, six installed
native author). Real faults at all fourteen sync boundaries, all four
outer child exec failures, pin mutation and wrong/unsafe image source,
non-success propagation, both no-replace boundaries, first-tier
evidence mutation/replacement, cancellation, timeout, SIGKILL,
delivery failure and seal checks. Actual first-tier and second-tier
reports/receipts compared with independent external byte oracle.

Requires caller-provided canonical recovery intent token, held
authorities and exact R28-BF image descriptor; initial GUI operation
and intent selection remain separate. No automatic retry or rollback.
No physical durability, hosted or owner certification.
[ABI](ABI.md). Run ./r28bg/verify.sh in private lab; --new-only skips
frozen regression; --require-external exits 3 after bounded checks.
