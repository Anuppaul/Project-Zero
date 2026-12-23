# R22-G-ALT experimental client progress ABI v1

Linux x86-64 System V; position-independent `engine.bin` mapped RX.
Entry offsets in `engine.map`. Independent client component pinned to exact
R22-D1 SDK (R22-D2 bootstrap). Existing server public ABI is unchanged.
Caller supplies aligned writable 128-byte state, an immutable readable span of
length 0..1048576 (nonnull pointer even for empty), distinct from state and SDK,
and exclusively owned connected AF_UNIX stream fd >= 3. No simultaneous calls
on the same state, no mutation of bytes or FD until terminal. The caller owns
the FD and mapping, closes/releases them after terminal. Valid pointer ranges
are caller obligations, not runtime pointer sandboxing. Initialization adopts
nonblocking/CLOEXEC flags and same-UID kernel peer policy from R22-D.

| Offset | Field |
|---:|---|
| 0..31 | R22-D v1 network context |
| 32 | u32 phase: 0 request header, 1 body, 2 shutdown, 3 receipt, 4 exact EOF, 5 done, 6 failed |
| 36 | u32 offset within active span |
| 40 | u64 source length |
| 48 | u64 FNV-1a-64 of successfully sent bytes |
| 56 | immutable source pointer |
| 64..87 | request/receipt frame |
| 88 | one-byte EOF scratch |
| 89..127 | reserved initialized to zero |

- `engine.init(state,sdk_base,int fd,body,uint64 length)` -> 0 or -1.
  Null arguments or oversize reject without touching state. Valid parameters
  reset the whole state, prepare request header and hash; SDK verifies/adopts
  descriptor under one absolute second. Rejected descriptor ends phase 6.
- `engine.step(state,sdk_base,int ready)` -> phase 0..6. Terminal is idempotent
  even without SDK/ready. Every nonterminal step checks absolute clock, even
  when not ready. If ready, at most one nonblocking send/read/shutdown syscall,
  max 4096 payload bytes; then clock rechecked. EINTR/EAGAIN pending without
  offset change; positive partial sends update digest on exactly sent span.
  Receipt must match all 24 bytes (magic/version/type/reserved, length, digest)
  and exact EOF within budget. Failure invalidates context and sets phase 6.
  DONE means peer receipt validated, not authentication or committed storage.
  Scheduling and local blocking I/O are outside hard deadline guarantee.
- Caller drives phases 0–2 on writable, 3–4 on readable (also on error/hangup),
  calls nonready steps to enforce expiration, and closes terminal FDs.
- FNV is noncryptographic; bounded state is cooperative isolation, not a hostile
  same-process code boundary. SDK base must be trusted. No network listener.

## Standalone client wrapper

`client fd1 [fd2 ... fd16]`, distinct decimal inherited descriptors 3..INT_MAX,
automatic verified bootstrap. stdin is exactly one little-endian u64 length
followed by that many bytes for each FD in order, then EOF. All source input is
collected before session init; malformed/oversize/trailing input fails before
any request. One mmap of N * 1 MiB with demand paging. Each active state visited
once per poll cycle (10 ms timeout); terminal descriptors closed independently.

stdout consists of ordered 24-byte records, no body:
u32 zero-based index, u32 status (0 success/1 failure), u64 length, u64 digest,
little endian. Failed records have zero length and digest. Local stdout output
after all network sessions terminal; can block/fail independently.
Exit 0 all success; 1 invalid invocation/source, session failure or output
failure; 2 bootstrap/global setup/poll failure. Exact R22-E and R22-F1 wire
compatible; wrapper output intentionally differs from R22-E raw receipt.

Supplemental experiment; canonical R22-G remains selected. Same wire and state layout, independent literal artifact.
