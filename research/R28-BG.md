# R28-BG — Native two-tier recovery workflow

37,381-byte direct literal static Linux x86-64 ELF, plus exact pinned
46,205-byte R28-BF supplied on FD8 (83,586 bytes combined).
[Implementation](../r28bg/README.md) · [ABI](../r28bg/ABI.md) ·
[Native tests](../r28bg/tests.txt) · [Xorg](../r28bg/xorg.txt) ·
[Native author](../r28bg/author.txt) · [Replay](../r28bg/verify.txt).

Three embedded first-tier native executables plus exact size/SHA-256
verified private copy of R28-BF sealed before any recovery child.
Native recovery, publication, independent inspection, native derivation
of original digest and observed storage identity, actual raw wait
handoff into R28-BF and exact final report. No Python or shell runtime.
20 native, 4 actual private Xorg and 6 installed native-author groups:
all fourteen sync fault boundaries, tampered image bytes and postseal
source mutation, four outer child exec failures, both no-replace
boundaries, first-tier evidence mutation/replacement, verified
non-success propagation, cancellation, timeout and actual SIGKILL.

Requires supplied intent token, authorized descriptors and exact
R28-BF image; no automatic retry/rollback or initial GUI/intent
selection. Stage failure may leave evidence. No physical durability,
authenticated provenance, same-UID hostile isolation, hosted or owner
certification. Frozen 2,993 external acceptance baseline unchanged.
Next R28-BH native intent selection and workflow dispatch.
