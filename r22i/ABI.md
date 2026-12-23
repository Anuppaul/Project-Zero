# R22-I experimental pinned external network SDK loader

Linux x86-64, System V, 4 KiB pages, exact R22-H v1.0 package. No compiler, assembler, dynamic linker, external crypto library or AF_ALG required.

## Native SHA-256

`sha256(const void *data, uint64_t length, void *digest32) -> int` at sha256.bin offset zero. Returns 0 on success and -1 on null arguments, input length above 1 MiB, or pointer-end overflow. Nonnull pointers must designate valid readable/writable spans, stable for the call; no arbitrary bad-pointer containment. Reads exactly length bytes (zero allowed), emits 32-byte standard big-endian SHA-256 digest. Uses fixed stack workspace, scalar 32-bit rounds, big-endian words, standard IV and constants, one/two-block final padding. No external data or runtime crypto dependency.

## Pinned loader

`load(const char *path) -> void *` at loader.bin offset zero. Returns base of new anonymous private 8,192-byte RX mapping or null. Nonnull path must be valid NUL-terminated caller-owned memory; caller is responsible for choosing an appropriate local file path and lifetime. Package bytes may be hostile; path selection is **not** an arbitrary-device sandbox. Open with `O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK`; final symlinks rejected, intermediate path traversal not confined. Open occurs before fstat, so arbitrary special paths should not be supplied by an untrusted caller. Nonblocking prevents ordinary FIFO open hang, not regular-file I/O stalls.

1. Open local file, fstat, require regular file of exactly 6,335 bytes.
2. Allocate bounded anonymous RW snapshot (not file-backed), read exact image and require EOF, retry EINTR on read only, close file descriptor once. Source may change; the copied snapshot alone is authoritative.
3. Compute native SHA-256 over snapshot and require hard-coded digest `a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290`.
4. Check exact metadata through unchanged R22-H structural resolver, export ID 1/ABI 1. Resolver does not execute package bytes.
5. Change anonymous mapping RW to RX using mprotect; return pointer only on success. On failure discard allocation and close owned FD; never request RWX. New mapping tail zero from anonymous allocation. Caller later munmap(base,8192); do not mutate or remap while in use. Multiple loads return distinct snapshots, no implicit cache.

Consumers resolve exports with unchanged R22-H `resolve(base,6335,id,1)`; consult [catalog ABI](../r22h/ABI.md). No code is called from package by loader itself. Pin is exact identity relative to trusted loader binary, not signature, generalized package trust, anti-rollback or remote authentication. An in-process adversary can manipulate memory/protection; this is not process isolation.

## External exchange consumer

`exchange PACKAGE [a|b|f]` loads package before reading source. It uses the tested R22-H native exchange logic with new external load/lookup preamble (no embedded package), resolves all five entries and calls one shared SDK boot. Input is exact u64 LE length (0..1 MiB), body and EOF; output is u64 LE length, u64 SHA-unrelated FNV-1a transport digest and exact received body after both states succeed. Exit 0 success, 1 invalid args/input/output, 2 SDK/transport failure, 3 package load/lookup rejection. All paths/inherited kernel contracts from R22-H apply. Kernel reclaims mappings on fixture exit. Local package/source/sink I/O may block outside network deadline. No new public listener, global install, durability, or physical system claim.
