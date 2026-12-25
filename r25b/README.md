# R25-B — generalized native executable layout
[ABI](ABI.md) · [Frozen plan](PLAN.md) · [Research](../research/R25-B.md) · [Core plan](../research/CORE-PLAN.md)

pz-link2 (1,625 bytes) converts PZLAY02 explicit byte components into deterministic static ELF64 with separate page-aligned RX, R, RW segments (R/RW optional), NX stack and trailing RW BSS. It never chooses instructions or runs output. R25-A PZLAY01 remains frozen and independently usable; the new version deliberately refuses older wire magic. Runtime no shared libraries, Python, external linker or procfs.

## Try the actual fixture

    umask 077
    ./r25b/pz-link2 < r25b/fixtures/all-segments.pzl > /tmp/pz-segments-demo
    cmp /tmp/pz-segments-demo r25b/fixtures/all-segments.elf
    readelf -l /tmp/pz-segments-demo
    chmod 700 /tmp/pz-segments-demo
    /tmp/pz-segments-demo

Expected output: BSS followed by LF. Choose an unused private pathname: shell redirection is not exclusive. This reviewed fixture verifies BSS zero/read/write and cross-segment relocation. The SDK SHA fixture uses the unchanged R23-A 965-byte raw function with input in R and digest output in BSS. Negative fixtures intentionally fault when writing RX/R or executing RW/stack; execute only under the provided test harness (core dumps disabled).

The versioned contract is bounded, not a general ELF linker: classes sorted, first RX, optional R/RW, only the last RW component can be partially or entirely BSS, 32 components, 256 explicit relocations, 1 MiB mapped/file limit, 4 KiB Linux pages. Structural correctness is not proof of code safety; no arbitrary dynamic imports, untrusted runtime sandbox or durable output. 

## Verify

Run ./r25b/verify.sh with Linux x86-64 (4 KiB pages), Python, MCP SDK 1.29.0, GCC for conventional comparison only, user/network/PID namespace and chroot support. Actual linked images and reference byte oracle are tested, including kernel SIGSEGV protection checks and real MCP save. Benchmark regeneration: python3 r25b/bench.py. No hosted model telemetry or physical/production claims.
