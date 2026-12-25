# Native host-tool gate and optional host transport
Exact unchanged R28-A candidate, Linux x86-64. Trusted dbes-host-gate (5,913 B) operates on explicit inherited descriptors. Tool sizes and SHA-256 from independent exact archive pin, not caller path/manifest. No compiler/assembler/interpreter or runtime library in gateway.

| Selector | Native target | stdin | output |
|---|---|---|---|
| inspect | r25g/pz-core inspect | raw ELF | structural report |
| patch | r25g/pz-core patch | PZPAT01 | patched ELF |
| build | r26a/pz-sdk fixed catalog pin | PZSDK01 | built ELF |
| receive | r25g/pz-core receive candidate | PZ-BGF/1 | exclusive candidate file |
| decode | r24a/pz-decode candidate | PZ-BGF/1 | exclusive candidate file |

Invocation: dbes-host-gate SELECTOR ROOTFD [OUTFD]. Decimal FD numbers >=3, canonical, signed 32-bit bounded. Root caller-owned mode0700 published candidate; child dir 0755; tool owned regular mode0755 single-link exact size. Out FD mandatory only receive/decode, distinct owned 0700 directory, cannot alias candidate root. Receiver fixed basename candidate relative to fchdir-held output directory. fstatat nofollow, openat NOFOLLOW/NONBLOCK, compare metadata and identity, pread exact size, SHA-256 snapshot; executable memfd mode0500 seals 0x3f checked; dup to FD3 CLOEXEC, close_range >=4, execveat fixed argv/empty env. Leaf receives unchanged stdin/out/err; no authority FD survives exec (receiver cwd retains explicit directory authority). Gateway refusal exit1; otherwise native leaf status. Tool tampering before read rejects; after sealed hash cannot change execution. Tool-specific verification, not whole-tree check or sandbox. Same-UID hostile writer, mounts, parent and host environment must be excluded. This authoring pathway is separate from R28-C active state and does not mutate it.

Optional host overlay author.py, server.py, transport.py, legacy_contract.py, host_gate.py is trusted separately from candidate; no candidate Python imports. Host pins gateway bounded descriptor snapshot, seals it into memfd, Python subprocess invokes /proc/self/fd; native gateway itself uses execveat without /proc. Original wire/size limits and timeout retained. Both MCP generations supported, legacy basic structural check distinct from newer strict inspect. No candidate execution. Ancestor paths and operator-owned host code/environment trusted; save private no-replace mode0600; no physical durability guarantee. Original R28-A scripts frozen; use explicit hardened overlay.
