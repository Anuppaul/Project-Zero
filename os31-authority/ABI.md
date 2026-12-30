# PZAUTH01: immutable resource authority snapshots (prototype v1)

This is a machine-code predicate for the first record-native Project Zero OS milestone. It neither uses nor requires a hosted OS syscall, C runtime, firmware service, heap, floating-point state, privilege instructions, compiler or assembler. Python is external byte placement/relative-fixup and verification tooling. The actual callable artifact is 407 bytes of literal x86-64 machine code.

## Six-register contract

Calling convention: x86-64 SysV integer registers. A firmware/OS adapter is responsible for mapping its ABI to these registers. The caller must provide an immutable readable mapped span and a writable stack. Untrusted numeric identifiers or bitmasks are validated, but arbitrary numeric pointers are not in themselves a safe memory reference. The function does not fetch additional pointers or write into the supplied span.

| Register | Meaning |
|---|---|
| RDI | snapshot base address, nonnull, span must not wrap |
| RSI | exact extent (including header and all records) |
| RDX | authenticated subject identifier, nonzero unsigned 64-bit |
| RCX | resource identifier, nonzero unsigned 64-bit |
| R8 | requested operation bitmask, nonzero, only bits 0–5 |
| R9 | nonzero expected snapshot generation |
| RAX | 0 authorized; -13 denied; -22 malformed; -116 stale |

Callee-saved registers are preserved. The function uses 40 stack bytes for saved registers and makes no nested calls. Little-endian fields can be unaligned on x86-64. The return status uses a signed 64-bit value. Negative values are protocol status numbers (not dependence on any OS errno facility).

## Snapshot wire layout

Header (32 bytes):

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 8 | ASCII PZAUTH01 |
| 8 | 4 | version, exactly 1 |
| 12 | 4 | record count, 0–64 |
| 16 | 8 | nonzero generation |
| 24 | 8 | reserved, zero |

Records (32 bytes each), sorted in strictly increasing unsigned lexicographic order by (subject, resource); duplicates rejected.

| Relative offset | Size | Meaning |
|---:|---:|---|
| 0 | 8 | subject ID (nonzero) |
| 8 | 8 | resource ID (nonzero) |
| 16 | 4 | rights mask 1–63 |
| 20 | 4 | flags, zero for v1 |
| 24 | 8 | reserved, zero |

Prototype operation mask: 0x01 inspect, 0x02 read, 0x04 write, 0x08 signal, 0x10 map, 0x20 delegate. These names define the intended future operation domains; the predicate only checks membership and does not implement the corresponding resource operation. No wildcard or implicit grant exists. Requested bits must all be contained in one exact matching record. Empty policy denies all valid requests. A zero-grant record is invalid rather than equivalent to a grant.

Extent is exactly 32 + 32*count, at most 2,080 bytes. Every record is validated even after a matching grant (prevents a valid prefix and corrupted tail authorizing a call). Structural/request validity takes precedence over stale and authorization; a valid but stale request is rejected before checking its rights result. No state mutation, allocation or cache occurs, and the function's native run time is bounded by the admitted count (not a constant-time side-channel guarantee).

## Integration boundary

Publication means a trusted OS authority replaces the current immutable table; to revoke an entry, omit it in a replacement and increment the generation. A caller with an old expected generation fails when checked against the *current* snapshot. An old snapshot checked against its own generation will still authorize its original grant. This is intentional snapshot semantics, not a secure anti-rollback store, token forgery prevention, atomic publication mechanism, resource allocator, identity authentication, privilege-level enforcement or memory isolation. The surrounding OS must own the base pointer and generation, prevent caller rollback/forgery, map snapshots immutable, bind identifiers to authenticated execution actors, and perform the resource operation with an appropriate synchronization/publication contract. No concurrent modification of input memory is supported. Do not treat this predicate alone as an isolation/security-system qualification.

## Reproduction and native evidence

`python3 -B os31-authority/build.py` produces exact `authority.bin`.
`python3 -B os31-authority/test.py` executes the artifact in an RX mapping and independently decodes snapshots with a Python dictionary/set oracle. It checks exhaustive masks, signed/unsigned boundaries, every bit mutation of one canonical fixture, all truncations of a 2,080-byte table, invalid fields and ordering, thousands of seeded policy updates/requests and read-only exact guard-page spans. Benchmark calls via an external native literal-byte batch wrapper to amortize Python timing/FFI overhead; still includes native batch loop/call overhead and reflects only this machine. See `verification.log` for results.

SHA-256: `167e93a678f2b498d7c5e0c6bbe582b5df8d109173acc26e9f9551c3822b9cbe`.
