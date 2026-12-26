# R28-I runtime boundaries

Native: Linux x86-64, close_range, memfd executable/seals, flock,
execveat, trusted ELF loader and libsodium.so.23 (lab 1.0.18;
libc transitive). No Python, assembler or compiler in the native
admission or delegated native Core/SDK path. Lab only, same public
test root as R28-H. Direct NEEDED is libsodium.so.23 only.
Optional host: Python 3.12 standard library, MCP 1.29.0 for stdio
server; descriptor remapping uses a fixed Python subprocess and
sealed executable pinned by SHA-256, never builds instructions.
External verification: Python 3.12, cryptography, user namespace and
chroot. Isolated library copies are temporary installed host fixtures,
not distributed. No production dependency/security/legal attestation.
