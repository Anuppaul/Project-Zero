# R28-H — native authenticated DBES 1.1 laboratory authority

The separate `dbes-transition-11` manager (102,576 B) operates only on
frozen 1.0 RC2 and the exact DBES 1.1 R28-F candidate published by R28-G.
It uses literal machine bytes with a direct libsodium.so.23 dependency
for Ed25519, no compiler, assembler or runtime Python. Its public
laboratory root and record names/magics differ from R29-D; both domains
can exist together without sharing authorization.

[ABI](ABI.md) · [Research](../research/R28-H.md) · [Case matrix](cases.csv)

Run `./r28h/verify.sh` from the repo on Linux x86-64 to check source pins,
rebuild deterministic native ELF/hex, independently inspect artifacts,
and run the case matrix. Testing uses external Python 3 and cryptography,
actual Linux syscalls and unprivileged user namespace chroot. Test-only
probe executables and isolated copies of installed dynamic libraries
are disposable local fixtures, not release artifacts. Runtime libraries
are not redistributed. See [ABI](ABI.md) for the authority boundary.
Production custody/signing, hardware/remote monotonic anchor, physical
power-loss and hosted acceptance are not established.
