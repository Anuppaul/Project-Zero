# R31-A native record integration contracts

All sizes and numbers little-endian. The native components require actual mapped stable readable spans and writable output/stack; pointer arithmetic validation does not authenticate arbitrary physical/virtual pointer provenance.

## PZMEM001

SysV: RDI map, RSI bytes (1..65536), RDX stride (40..4096, multiple of 8), RCX writable 64-byte result, R8 result size 64, R9 descriptor version 1. Exact stride multiple; at most 1638 descriptors. Reject null/wrapping extents, overlap of input/output, zero page count, physical alignment or exclusive-end overflow, any overlapping ranges. Accept unknown descriptor type as non-conventional rather than claim its ownership. 0 success or -22 invalid. Writes nothing on failure; no Linux/syscall or firmware call.

Output: 8-byte PZMEM001; version u32=1; descriptor count u32; total pages u64; type-7 conventional candidate pages u64; maximum exclusive physical end u64; lowest conventional start u64 (all-ones sentinel if none); conventional descriptor count u64; reserved u64 zero. Count is a summary, not mapping, allotment or admission to free allocator. Firmware entry separately checks virtual alignment.

## Event admission

SysV: RDI authority snapshot, RSI exact bytes, RDX queue, RCX queue size 1056, R8 48-byte request, R9 request extent 48. Request fields are five u64 (subject, resource=1, expected generation, event ID, logical ready tick) and two u32 (priority, reserved=0). Enqueue requires signal right 0x08. No raw mutable request overlap with queue/snapshot admitted. Authority is checked before queue update; stale/denied/malformed status propagates unchanged; scheduler errors propagate. Does not authenticate subject or enforce hardware privilege; caller is trusted root transaction owner. Independent privileged take/cancel API exists in PZOSQ001; untrusted access to it is not allowed by design.

## Firmware payload

Microsoft x64 PZBOOT01 records as specified in os31-boot. Preserves Win64 nonvolatile GPRs across internal SysV calls. Validates handoff magic/version/size, metadata matching registers, flags, descriptor count, then runs the native memory summary. Private stack owns the initial queue and a read-only grant fixture; native admission accepts three events, refuses unauthorized/stale/duplicate requests, extracts all three in priority and eligible-time order and verifies empty state. EFI_SUCCESS only after completed checks; malformed/map overlap returns EFI_COMPROMISED_DATA; internal contract failures return EFI_ABORTED. Native app does not execute worker code or take ownership of RAM. No kernel launch yet.
