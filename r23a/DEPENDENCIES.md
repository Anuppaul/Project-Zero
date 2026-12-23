# Dependencies and provenance
Original native artifacts are Project Zero Apache-2.0 software; upstream full LICENSE and NOTICE included. Original ABI research documents retain their applicable file/license map, CC BY 4.0 terms included. No host libraries or third-party binaries redistributed by profile.

- authority-handoff, client, cache, exchange, ping: Linux x86-64 glibc loader, dynamically linked libsodium.so.23 (which uses libc.so.6). Sodium Ed25519, system library license applies separately. Kernel features listed in ABI.
- store-commit/get/snapshot/check/recover and local-exchange: static syscall-only ELFs; storage SSE4.2 CRC32C, network 4 KiB pages/vDSO or fallback and nonblocking Unix stream socketpair.
- Raw loader/resolver/SHA256 and network images: same SysV/VM contracts, no shared libraries.
- Host external packaging/verifier: Python 3 standard library; smoke oracle also needs Python cryptography Ed25519 and ctypes. These tools are not native SDK execution code, nor bundled dependency wheels.
- Historical measurements on lab host: loader 225,672 B, libc 1,995,216 B, libsodium 375,496 B = 2,596,384 installed bytes; not an exclusive mapped memory total. Current actual inventory is measured in the report.
- Runtime compatibility is feature-dependent, not inferred from distro or kernel version alone; explicit probe and failures required. Profile integrity relies on independently trusted catalog and archive digest; hashes are not publisher signatures. Reproducibility is for the frozen packager/runtime compressor.
