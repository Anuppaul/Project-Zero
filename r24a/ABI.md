# PZ-BGF/1 native line transport, R24-A lab

Linux x86-64, argc exactly 2: pz-decode OUTPUT. stdin blocking binary byte stream. No stdout or stderr output. Exact header ASCII "PZ-BGF/1 linux-x86_64-elf" followed by LF; positive canonical ASCII decimal size 64..1048576 followed by LF; 1..8192 records, each ending LF, then EOF. No empty records, CRLF, spaces, uppercase hex, trailing blank lines or extra input. Wire bound 3 MiB. Record grammar matches frozen framework/bridge.py:
- h followed by one or more lowercase hex byte pairs.
- z followed by canonical positive decimal count: append zeros.
- c followed by canonical positive decimal distance, comma, canonical positive decimal count: copy from that distance in already-produced bytes, allowing forward overlapping copy.

All counts bounded by 1 MiB and remaining declared size, distance cannot exceed output produced. Require exact expansion length. Basic ELF checks match the reference: ELF64 little endian x86-64 ET_EXEC, header/program-header entry sizes, table bounds, 1..128 program headers, PT_LOAD file/memory range and alignment, entry in file-backed executable segment. Not a loader, malware detector, full ELF verifier, sandbox, or proof of functional correctness. SHA-256 checked externally; native receiver never chooses opcodes, resolves symbols or computes relocations.

Only after validation creates OUTPUT using O_EXCL|O_NOFOLLOW, writes exactly declared bytes, fchmod 0600. Caller must keep destination pathname/ancestors stable and trusted; no hostile same-UID rename guarantee. Retry interrupted read/write, block SIGXFSZ to clean partial output on EFBIG. Ordinary output failure attempts unlink of newly created file; no guarantee after forced kill or physical power loss. No fsync durability protocol. No automatic execution, chmod +x or implicit overwrite. Exit 0 success; 1 arity; 2 malformed input or basic ELF refusal; 3 I/O refusal or cleaned output failure; 4 cleanup failed, inspect possible residue. External sandbox/time limits needed for untrusted blocking input. No shared libraries, procfs or runtime Python dependency.

Host transport.py is optional: validates JSON field framing and produces native wire without expansion; native receiver enforces record semantics. Historical JSON/MCP contract remains unchanged. No live multi-client integration claimed.
