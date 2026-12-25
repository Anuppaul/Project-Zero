# Native SDK service ABI v1
Linux x86-64 SysV, 16-byte-aligned RX components, IDs 100–105, version 1. All returns are signed i64: nonnegative result or negative Linux errno. No libc, runtime language, path lookup or hidden descriptor acquisition. The caller grants a stable open descriptor and owns valid mapped buffers and resource/flag policy; numeric bounds do not establish memory safety or descriptor ownership. Preserve callee-saved registers; syscall clobbers follow SysV.
 
| ID | Call | Success |
|---|---|---|
| 100 | read_some(i32 fd, void* buf, u64 len) | Bytes read, zero EOF |
| 101 | write_all(i32 fd, const void* buf, u64 len) | Exact length |
| 102 | pread_some(i32 fd, void* buf, u64 len, i64 offset) | Bytes read, zero EOF, position unchanged |
| 103 | pwrite_some(i32 fd, const void* buf, u64 len, i64 offset) | Bytes written, position unchanged |
| 104 | monotonic_ns() | CLOCK_MONOTONIC nanoseconds, signed i64 |
| 105 | wait_fd_until(i32 fd, u32 events, i64 absolute_ns) | Raw positive poll revents or zero timeout |

I/O length 0..65536; negative fd returns EBADF, oversize or overflowing buffer end returns EINVAL. Positioned offsets must be nonnegative and offset+length <= INT64_MAX. After numeric validation a zero-length request returns zero without a kernel fd check. Nonzero calls retry EINTR; read/pread/pwrite can be short. write_all continues partial positive writes, returns EIO on zero progress, and may leave partial external effects before a negative error (including EAGAIN). Default SIGPIPE can terminate process; caller owns signal policy. pwrite rejects O_APPEND after F_GETFL, but caller must exclude concurrent flag changes; no claim of durability or transactionality. Clock rejects unrepresentable results with EOVERFLOW. wait accepts POLLIN=1, POLLOUT=4, or both=5; deadline nonnegative, at most 60 seconds into the future at check (EINVAL otherwise). Expired deadlines make a zero-time poll (ready still reported). EINTR recomputes remaining time against the original absolute deadline; interrupted already-expired poll returns EINTR. POLLNVAL maps to EBADF; other revents including HUP/ERR are returned. Readiness is not a guarantee that subsequent blocking operations finish by deadline.

## Independent NativeRelay request v1
Exactly 48 little-endian bytes on stdin, followed by EOF: `<8s6I2Q`: magic PZIOREQ1, mode (1 stream, 2 positioned), source fd, destination fd, length (1..65536), readiness timeout ms (0..60000), reserved zero, source offset, destination offset. Distinct inherited fds >=3; stream offsets both zero; positioned offsets within signed range and no offset+length overflow. No CLI arguments. Wait for source readiness, read one bounded chunk or positioned range, complete write of returned bytes (loop positioned writes); success writes an exact little-endian u64 count to stdout, including EOF zero. Exit 1 usage, 2 malformed request, 3 component/I/O failure, 4 readiness timeout. Failure emits no success count; partial effects, aliasing of distinct descriptors, concurrent resource mutation, blocking operations and persistence are caller concerns. No file path or ambient access is used.

## Reviewed test probe (not production ABI)
32-byte little-endian `<IiQqII`: service ID, fd, length, offset/deadline, poll events, reserved zero; followed by EOF. Installs native SIGUSR1 handler without SA_RESTART; stderr R marks header accepted. Stdout signed i64 result and u64 signal count followed by read payload if positive. Writes use 0xA5 fill. Used for syscall oracle and interruption tests.
