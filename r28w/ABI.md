# R28-W native export contract (Linux x86-64)

All earlier R28-V startup, display admission, geometry, counters, keyboard, map/heartbeat and signal rules apply. Only the explicit Export action produces row bytes. Format: three fixed six-digit ASCII decimal values, comma separators and LF, 21 bytes total.

| Descriptor 1 | Native behavior |
|---|---|
| Writable pipe/FIFO | Private pipe2(O_NONBLOCK\|O_CLOEXEC); stage exactly 21 bytes, close private writer, splice private read endpoint to stdout with SPLICE_F_NONBLOCK. |
| Writable connected stream socket, AF_UNIX/INET/INET6 | SO_TYPE, getpeername, fstat display alias comparison; sendto(MSG_DONTWAIT\|MSG_NOSIGNAL). |
| Other descriptor or failed metadata/admission | No CSV write; visible failure; a later explicit retry is permitted. |

No mutation of borrowed flags. No close of borrowed fd 1. Scratch frame offsets: +0x878 sink kind; +0x87c delivered count; +0x880 permanent partial latch; +0x884/+0x888 private pipe descriptors; +0x900/+0xa00 stat buffers. All owned temporary pipe endpoints closed on normal terminal paths, process exit closes them on cancellation.

The exporter uses one absolute 3-second monotonic operation deadline, intersected with existing active display deadlines. Each transfer requests only the remaining bytes and retries EINTR/EAGAIN with readiness and the same deadline. Positive progress is checked by the shared native helper (EAX=result, EDX=previous count; EAX=updated count or -1). Terminal helper takes count in EAX and returns 1=complete, 2=zero, 3=partial. Only 21 bytes yields success; a zero-count failure allows explicit retry; a terminal partial count permanently disables further export in that process and displays a distinct status even after counter changes or resize. Signals exit 130/143, display timeout 4. No rollback of already transferred bytes; no guarantee of peer receipt, file durability or transaction isolation against other writers. Do not share output with unrelated writers; stable descriptor identity and normal Linux scheduling/kernel responsiveness required. Kernel metadata calls and uninterruptible kernel states are not hard-real-time bounded. This contract does not guarantee persistent storage or arbitrary-device writes.

The external progress oracle tests 841 combinations and truncated inputs using an independently linked literal ELF containing exactly the same two helper routines. Real 21-byte kernel short writes were not induced; the actual app's partial-latch path is not an end-to-end short-write observation. Socket tests use local connected Unix socketpairs, not IPv4/IPv6 output peers; actual filesystem paths remain externally gated.
