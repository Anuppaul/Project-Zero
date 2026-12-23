# R23-D fixed release record ABI (lab only)

The sole approved release is the frozen R23-A profile 1.0.0 plus the R23-B and R23-C tools. Integers little endian. The signed message is exactly bytes 0–191; signature is raw Ed25519, no textual encoding.

| Offset | Length | Meaning |
|---:|---:|---|
| 0 | 8 | ASCII PZSDK001 |
| 8 | 4 | Format 1 |
| 12 | 4 | Release 0x00010000 |
| 16 | 32 | Embedded lab public key e907e7a769483ff99ee47e9e7b23e557050248fdc3e998ef8b45003190ff94a9 |
| 48 | 36 | Catalog: size 10116, then SHA-256 |
| 84 | 36 | Archive: size 41012, then SHA-256 |
| 120 | 36 | Profile verifier: size 4877, then SHA-256 |
| 156 | 36 | Static launcher: size 3065, then SHA-256 |
| 192 | 64 | Ed25519 signature |
| 256 | 10116 | Original profile.json bytes |
| 10372 | 41012 | Original gzip archive bytes |
| 51384 | 4877 | Original verify-profile ELF bytes |
| 56261 | 3065 | Original launch-static ELF bytes |

The 4,272-byte ELF reads only stdin through EOF (59326 required, 59327 maximum); command-line args are ignored. EINTR read retry; excess, short or invalid record exits 1; read failure or sodium initialization failure exits 2. Exact record, exact embedded 192-byte header, valid Ed25519 signature and all four matching SHA-256 digests exit 0. Only accept zero; loader errors and signals can produce different statuses. No output, extraction, file launch or package storage writes. Input can stall indefinitely without EOF and has no internal deadline. Loader environment, library search path, host/kernel and verifier bytes are trusted.

Raw 1502-byte module entry: System V AMD64 int verify(const void *packet, size_t length, verify_fn callback). Requires immutable accessible record for duration of call and trusted initialized libsodium crypto_sign_verify_detached callback. Returns 0/1. Pointer null/overflow and exact length checked, but cannot validate arbitrary pointer accessibility. Wrapper allocates 59328-byte private input stack buffer and never reopens artifact paths. Header comparison pins domain, format, version, key, length and digests, then signature validation with embedded key, then native SHA-256 of each payload. Inherited R22-I SHA module and R22-L ELF layout. RX and RW separate PT_LOAD, GNU_RELRO, non-executable stack. No new compiled or assembled executable bytes.

Public deterministic test signer is intentionally reproducible by anyone; never use as a production trust root. Pins are independent of signature and cannot be overridden even by that signer. No rotation, revocation, freshness, anti-rollback, release discovery, extraction, atomic install, or subsequent pathname identity guarantee. This approves the bytes read, not reopened files; no integration into R23-B/C yet. No publisher identity assertion beyond the test fixture.
