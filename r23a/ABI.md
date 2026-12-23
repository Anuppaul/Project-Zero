# Project Zero laboratory SDK profile 1.0.0

Linux x86-64, SysV raw function ABI, 4 KiB pages for network modules, SSE4.2 for static storage. Handoff needs Unix socketpair/SCM_RIGHTS/SCM_CREDENTIALS, SO_PEERPIDFD, openat2, pidfd, timerfd, signalfd, trusted procfs and kernel random source. Profile version names the exact frozen component set, **not** an independently negotiated cross-family ABI or production stability promise.

## Authenticated lifecycle (lab public test keys only)

| Executable | Arguments | Standard I/O |
|---|---|---|
| authority-handoff | CONTROL_FD ROOT_FD a\|b QUERY_UID ADVANCE_UID BROKER_PID BROKER_UID BROKER_GID | stdin exact 64-byte response secret then EOF; no stdout |
| client | SOCKET_FD a\|b q\|a | advance stdin exact 6,663-byte ticket then EOF; verified record stdout |
| cache | SOCKET_FD CACHE_DIR_FD a\|b q\|a | same advance input; successful exact 6,567-byte record output |
| exchange | SOCKET_FD CACHE_DIR_FD a\|b [a\|b\|f] | u64 LE body length (0..1 MiB), body, EOF; u64 length, u64 FNV-1a, body |
| ping | SOCKET_FD CACHE_DIR_FD a\|b DATA_FD | independent inherited connected stream; u32 minor + u64 FNV-1a receipt stdout |

All inherited FDs >=3; private roots dedicated, owner effective UID, mode 0700. The actual broker creates the control AF_UNIX SOCK_SEQPACKET pair, receiver SO_PASSCRED enabled before packets, each control packet one byte C and exactly one SCM_RIGHTS FD with matching kernel PID/UID/GID credentials. Original broker pinned by SO_PEERPIDFD. Distinct transaction roles checked before mutation. Exactly one connected transaction stream per request. Five-second worker timeout, six-second supervisor timer; not guaranteed during blocked kernel I/O or supervisor suspension. Query-only cannot advance; signatures and sequence transition checks unchanged.

Wire request/response exact 6,695 bytes, little endian, half-close and EOF. Request fields: magic PZANCQ01 at 0, 16-byte deployment ID at 8, op u64 at 24, signed transition 6,567 bytes at 32, 64-byte deployment auth at 6599, nonce 32 at 6663; query has zero transition/auth. Response: PZANCR01, deployment at 8, nonce at 24, status u64 at 56 (0 success/current, 1 conflict/current, 2 absent), current transition at 64, Ed25519 response signature at 6631. Advance ticket is first 6663 request bytes. Cache derived state, authority exact active.pkg is signed ticket. No atomic broker death/rename guarantee; fresh signed query after uncertain outcome. Client/cache exit 0 success, 1 malformed CLI, 2 authenticated empty, 3 conflict, 4 failure; cache 5 rename occurred with uncertain directory sync. Consumer exit 0 success, 1 malformed app/CLI, 2 transfer/runtime, 3 authentication/cache rejection. Signals may terminate. Probe exact outputs, do not treat any nonzero as success.

## Static transaction store

Commands store-commit, store-get, store-snapshot, store-check, store-recover each accept one dedicated private directory. commit: exact 4096-byte transaction + EOF; get: 16-byte LE generation/object ID, UINT64_MAX latest; snapshot: full journal. check/recover no stdout. Status 0 success, 1 invalid/I/O, 2 uncertain publication, 4 missing, 5 generation conflict, 6 capacity. Recovery validates current and discards pending, never promotes pending. 256 generations max, 15 sorted unique changes per commit, 240-byte value, tombstone length 0xffffffff. 4096-byte record: u64 generation at 0, u32 count at 8, PZT1 at 12, entries 256 bytes from 16 (u64 id, u32 length, u32 reserved zero, payload); CRC32C at 4092 over preceding bytes. Snapshot PZTV1 plus three NULs, u64 count then records. CRC is not cryptographic authentication. Independent storage transaction is **not** atomic with network or authority commit.

## Local pinned network SDK

local-exchange PACKAGE [a|b|f] uses exact v1.0/v1.1 hash-pinned image, not live authority, same framed payload/receipt and statuses 0/1/2/3. Minor 1 is metadata-only, no new functionality. Both 6335-byte PZNETSDK images have 160-byte exact canonical header, 3 components and 5 exports. Raw SysV functions at offset zero:

- sha256.bin: int sha256(data,length,digest32), max 1 MiB, returns 0/-1. Caller pointers valid.
- resolver.bin: void* resolve(base,6335,export_id,abi_version); IDs 1..5 and ABI 1; returns null for invalid header/id/version. Structural only, not code authentication.
- loader.bin: void* load(NUL-terminated path), exact allowed digest + header, private 8192-byte RX snapshot or null. Caller munmap; trusted path selection, no arbitrary device path safety.

Export offsets: boot 160, receiver.init 4384, receiver.step 4518, client.init 5360, client.step 5530. Raw functions require callable trusted bytes, valid stable pointers, caller-owned mappings; no RWX. Packaged original ABI documents and dependency inventory provide detailed call contracts.

## Limitations

Laboratory credentials and public pins are not production trust. Do not expose to internet or use real secrets. Listener excluded (host EPERM); distinct live transaction UIDs, privileged broker adversaries, physical power-cut/Ubuntu acceptance, production signing, general executable sandbox, universal AI/OS and cross-family atomicity unverified.
