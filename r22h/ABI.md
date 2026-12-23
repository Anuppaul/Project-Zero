# R22-H experimental networking SDK catalog v1.0

Linux x86-64 System V; 4 KiB page and kernel auxv constraints inherited from [bootstrap](../r22d2/ABI.md). The catalog is a packed, position-independent, immutable image containing exact frozen public components. It is not a general dynamic linker, signed package, or untrusted executable loader.

## Header (160 bytes, little endian)

| Offset | Field |
|---:|---|
| 0 | 8-byte ASCII magic PZNETSDK |
| 8 | u32 major = 1 |
| 12 | u32 minor = 0 |
| 16 | u32 header size = 160 |
| 20 | u32 exact image length = 6335 |
| 24 | u32 component count = 3 |
| 28 | u32 export count = 5 |
| 32..79 | Three 16-byte component records: u32 ID, ABI version, image-relative offset, length |
| 80..159 | Five 16-byte export records: u32 ID, ABI version, image-relative entry address, owning component ID |

Components start on 16-byte boundaries; padding zero. See [catalog.json](catalog.json) for exact digests and offsets. Bootstrap, server and client are exactly the previously published byte blobs; private optimized R22-F1/G1 engines are not public exports.

| Export ID | ABI version | Image offset | Function |
|---:|---:|---:|---|
| 1 | 1 | 160 | boot(initial_stack, mode) -> SDK base or zero |
| 2 | 1 | 4384 | receiver.init(state, sdk, fd, buffer, capacity) |
| 3 | 1 | 4518 | receiver.step(state, sdk, ready) |
| 4 | 1 | 5360 | client.init(state, sdk, fd, body, length) |
| 5 | 1 | 5530 | client.step(state, sdk, ready) |

## Native lookup

`resolve(const void *base, uint64_t mapped_length, uint32_t export_id, uint32_t abi_version) -> void *` at resolver.bin offset 0. Returns null for null base, wrong exact length, pointer-end overflow, unknown ID/version or any byte of noncanonical header. Checks full fixed 160-byte header before looking up an entry. No partial/truncated/trailing image support; minor version exact, no negotiation. Input range must actually be readable and valid, with stable lifetime. A caller requesting a valid length from an unmapped pointer violates the contract. Resolver itself never dereferences any entry or executes the image.

**Integrity boundary:** native lookup compares metadata only; a changed code byte with unchanged header still resolves. Use independently trusted published hashes and exact frozen component comparison before mapping or executing any external bytes. `check_catalog.py` is a development verification tool, not a runtime signature verifier. The fixture embeds its validated image directly in a static RX segment. Do not execute arbitrary external images or change them after checking. No native external package loader, signature trust policy or process isolation in this prototype.

Call contracts are exactly [R22-F receiver](../r22f/ABI.md), [R22-G client](../r22g/ABI.md) (128-byte state, one 4 KiB nonblocking body syscall per ready visit), and R22-D2 boot. Mapped bootstrap SDK page shared by both states and sealed RX. Caller owns buffer, FD and SDK lifetime. Local same-UID socket trust/one-second absolute budget unchanged. Receipt is in-memory digest, not authentication/durability.

## Independent native exchange fixture

`exchange [a|b|f]` default automatic, required-bound or forced-fallback. stdin exact little-endian u64 length (0..1 MiB), body, EOF. Invalid/torn/trailing input rejected before socket creation. Resolve five exports, map distinct 1 MiB source and destination spans, boot once, create internal AF_UNIX stream pair, initialize both states with same SDK, phase-specific poll (10 ms timeout), visit both including nonready states. Both terminal phase 5, exact length, equal digest and equal body required. Close both socket descriptors before output. stdout: little-endian u64 length, u64 FNV-1a digest followed by received body, emitted only on validated transfer. Exit 0 success; 1 invalid invocation/framing/output failure; 2 runtime/SDK/protocol failure; 3 catalog rejection. Kernel reclaims mappings on exit. Broken pipe may cause SIGPIPE. Local source/sink may block outside network deadline; no public listener or remote authentication.
