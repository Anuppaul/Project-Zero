# R28-AZ — Integrated sealed native resync supervision

Bounded cloud candidate, 17,349-byte literal machine-code Linux x86-64
ELF. [Implementation](../r28az/README.md) · [ABI](../r28az/ABI.md) ·
[Native tests](../r28az/tests.txt) · [Xorg](../r28az/xorg.txt) ·
[Author](../r28az/author.txt) · [Replay](../r28az/verify.txt).

Exact sealed producer and independently sealed verifier execution;
actual owned-child raw wait status passed directly to verifier, sealed
receipt, exact captured result and actual verifier status, original
authority recheck and bounded PZRSSUP1 report. 20 native groups, four
actual private Xorg and six installed native author groups. Actual
partial sync and read faults, invocation/exec/seal failures, producer
and verifier SIGKILL, parent death, cancellation/deadline, backpressure.

No claims of authentication, current-state proof, physical durability,
or hostile same-UID isolation. The unkeyed envelope and historical
caller context require independent validation and external acceptance.
Frozen 2,993 acceptance baseline unchanged. Next R28-BA independent
native supervised resync envelope inspection.
