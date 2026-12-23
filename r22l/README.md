# R22-L release verification experiment

**Public test key only. Anyone can reproduce the test signer.** Never use this build for release authorization.

From repository root on Linux x86-64 with glibc, libsodium.so.23 and Python cryptography for tests

```sh
bash r22l/verify.sh
cat r22l/v0.manifest r22h/network-sdk.bin | r22l/verify
cat r22l/v1.manifest r22j/network-sdk-v1.1.bin | r22l/verify
python3 r22l/test.py bench
```

The last command refreshes timings.csv. The ELF reads one 6,479-byte stdin record through EOF. It exits 0 for approval, 1 for invalid content or size, 2 for a read or sodium initialization failure. Dynamic loader errors may have other statuses. Only accept zero. No stdout, writes to package storage or execution of package code. Input can block.

| Byte offset | Field |
|---:|---|
| 0 | ASCII PZREL001 |
| 8 | 32-byte Ed25519 public key |
| 40 | u32 LE minor 0 or 1, implicit major 1 for this catalog |
| 44 | u32 LE package length 6335 |
| 48 | SHA-256 of matching frozen package, 32 raw bytes |
| 80 | 64-byte Ed25519 signature over bytes 0 through 79 |
| 144 | Package bytes |

The two approved 80-byte messages are embedded in the verifier. It compares every field before calling libsodium with the embedded public key ea5f579947546714c9fda50a9a9560bcba2735260f0dc89a434349da49756f7d. It then hashes the supplied payload with R22-I and compares the signed digest. No key discovery, key rotation, expiry or replay tracking. Both approved versions are valid independently.

Raw verify.bin offset zero uses System V AMD64 int verify(const void *packet, size_t length, verify_fn callback). Supply an immutable readable record for the entire call and a trusted initialized libsodium crypto_sign_verify_detached function pointer. Returns 0 or 1. Trust includes host, library search paths, loader environment and callback. The standalone executable supplies the callback via dynamic relocation and holds its own input snapshot. An approval does not authorize a subsequent reopen of a pathname.

[Report](../research/R22-L.md) · [Plan](PLAN.md) · [Signatures and package hashes](SHA256SUMS)
