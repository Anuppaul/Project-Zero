# R22-D experimental network context v1
Linux x86-64 System V calling convention; position-independent raw RX component. Map the complete network.bin and use entry offsets from network.map. No mutable internal/global state; no external user-space library. Keep the loaded component alive for the lifetime of calls.

Caller supplies an aligned, writable 32-byte context, exclusive connected Unix stream descriptor (>=3), and valid buffers. No concurrent access to a context, no close/reuse/transfer/change of descriptor during calls, no overlapping context and buffers. This is an in-process ABI, not isolation from malicious callers or memory corruption. Caller closes descriptor; adopting it modifies the shared file-status flags (O_NONBLOCK) and sets FD_CLOEXEC. Peer check happens before adoption. On late fcntl failure some flag changes may have occurred.

| Offset | Bytes | Field |
|---:|---:|---|
|0|4|Version 1 (0 invalid)|
|4|4|Size 32 (0 invalid)|
|8|4|Bound descriptor|
|12|4|Optional positive PID pin; 0 unpinned|
|16|8|Absolute monotonic ns deadline|
|24|8|Reserved zero|

All API functions return signed int 0 success, -1 failure. 
- sdk.init(ctx, uint32 size, uint32 version, int fd, int pin): requires size=32/version=1, connected AF_UNIX SOCK_STREAM, matching effective UID, positive kernel peer PID and optional matching PID. Starts one second budget before credential verification. A correctly sized context is reset even on failure. No allocation.
- sdk.recv(ctx, dst, uint64 length): exact read, 0..4096 bytes, premature EOF fails; partial output possible on failure.
- sdk.send(ctx, src, uint64 length): exact send, 0..4096 bytes, MSG_NOSIGNAL; partial output possible on failure.
- sdk.eof(ctx): require immediate or eventual EOF before absolute deadline; unexpected byte fails.
- All spans check remaining budget even for length zero. Span failure invalidates an otherwise valid context; no retry with that context. A failed or completed transaction requires caller-managed descriptor lifecycle. Reinitialization starts a new transaction, never use it to extend an existing one.

No protocol framing is imposed by this SDK; consumers define it. R22-C's credential snapshot limitations apply. This is not remote authentication, cryptographic security or a stable production ABI.
