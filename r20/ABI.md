# R20 stream component ABI v1

System V AMD64 on Linux x86-64. Components are linked into the payload by the existing R11 byte resolver. All state is passed explicitly. No GTK objects, global state pages, or imports are used internally by these three components. They can be placed separately from the R11 host when a compatible loader is available.

| Entry | Arguments | Result |
|---|---|---|
| .sR | EDI fd, RSI callback address, RDX context pointer | EAX 0 on EOF, 1 on non-EINTR read error or callback rejection |
| .cI | RDI points to writable CRC context | void; initialize CRC and table |
| .cR | RDI bytes, RSI length, RDX CRC context | EAX 0 |
| .cF | RDI CRC context | EAX final CRC-32 |
| .wI | RDI writable stats context | void; initialize fields |
| .wR | RDI bytes, RSI length, RDX stats context | EAX 0 |

The reader uses the Linux read syscall on the borrowed fd, retries EINTR, and invokes the supplied callback once per positive read, with a read-only borrowed buffer, positive length ≤16,384, and the unmodified context pointer. Callback returns EAX 0 to continue; any nonzero return stops with status 1. The buffer expires when the callback returns. The fd is not closed. Calls preserve RBX/RBP/R12–R15 and balance the stack. The callback itself must observe the same ABI. The reader reserves 16 KiB of stack, so callers require adequate stack space. Nonblocking EAGAIN returns error; async cancellation is not implemented. Neither a null callback nor invalid pointers are validated.

CRC context requires 1,028 bytes aligned to 4: u32 running state at 0, followed by 256 u32 reflected polynomial table entries at 4. .cI clears and initializes the context. Polynomial 0xEDB88320, initial all ones, final complement; .cF does not mutate state. .cR accepts zero length and can be invoked repeatedly. Independent contexts may be used concurrently without sharing writable data.

Stats context requires 25 writable bytes aligned to 8. u64 byte count at 0, u64 LF count at 8, u64 word count at 16, u8 in-word at 24. .wI resets all fields. Whitespace is bytes 9 through 13 inclusive and ASCII space. NUL and other bytes are ordinary word bytes. Counts wrap modulo 2^64. The in-word flag spans callback boundaries. Independent contexts can be used concurrently.

The application adapters choose their own state page and import dprintf. The ABI fixture exercises split data, initialized CRC, stats boundary state, invalid fd, callback rejection and preserved registers. It does not prove all ABI behavior, concurrency or a guaranteed safety boundary.
