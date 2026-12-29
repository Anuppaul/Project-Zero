# R30-B — Native RGBX surface and X11 presentation

**Xorg lab subgate verified. R30-B full acceptance remains open for actual
XWayland/native Wayland qualification.** The candidate extends R30-A's
25-entry catalog to 28 entries; all old entries are unchanged.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 120 | resize_rgbx(dst, dst_count, src, src_count, packed_dims) -> i64 | 395 |
| 121 | x11_zput_header(out, drawable, gc, packed_dims, packed_xy) -> i64 | 113 |
| 122 | socket_exact(fd, buf, length, mode, absolute_ns) -> i64 | 460 |

New reusable runtime instructions total 968 bytes. Literal x86-64 hex,
external data packing/relocation, no compiler/assembler or runtime Xlib.
The native demo links all necessary components using the existing native
SDK selector and Core inspector. Candidate catalog SHA-256:
`7d5ac632267fd7d18402cae2f4207ea5d466742aa73b5348b090ff6dc6c8e14e`.
Native surface executable: 9,148 bytes, SHA-256
`26c9ba3e1a8a31bd6d67ff26a699ea0e5d625e670e9887b9440daf8c9d49df95`.

## Reusable component contracts

* **120**: src/dst are valid mapped u32 pixel spans, packed_dims four
  little-endian u16 fields SW, SH, DW, DH, all 1..1024; counts exact
  products, nonoverlapping spans, null and numerical pointer wrap refused.
  Nearest-neighbor copy: dst[y,x]=src[floor(y*SH/DH),floor(x*SW/DW)].
  Preserves all 32 bits; returns 0 or -EINVAL before any writes on bad
  descriptor. Caller provides stable memory, not arbitrary pointer safety.
* **121**: writable 24-byte span; nonzero drawable/GC; packed_dims
  width,height u16 positive with product <=16378; packed_xy signed
  x,y as two u16 bit patterns. Emits exact X11 PutImage ZPixmap header
  (depth 24, 32 bits per pixel, left pad 0). Returns total request bytes
  (header plus width*height*4), not bytes written. -EINVAL before writes.
  Caller validates negotiated server format and resource authority.
* **122**: caller supplies connected stable stream descriptor, writable
  buffer for mode 0 receive or readable buffer for mode 1 send,
  0..65536 bytes; absolute CLOCK_MONOTONIC ns positive, at most 60 seconds
  remaining at check. Empty returns 0 without I/O (fd/mode/length checked).
  Exact positive count, -EBADF/-EINVAL/-ETIMEDOUT/-EPIPE or kernel errno.
  Uses ppoll, nonblocking recvfrom/sendto with MSG_DONTWAIT and
  MSG_NOSIGNAL on send, retries EINTR/EAGAIN without sliding deadline.
  Partial progress on failure may remain externally visible. Borrowed
  descriptor flags never changed. No hard-real-time or hostile concurrent
  descriptor-owner guarantee; no TLS or general network protocol claim.

## Native demo

Invoke `surface-demo` with no arguments, connected authorized X11 stream
on FD3 (Unix/IPv4/IPv6), exact 16-byte MIT-MAGIC-COOKIE-1 on stdin plus EOF.
No ambient display discovery, raw secret output or authentication bypass.
Checks connected stream, strict setup framing, little-endian depth-24
32-bpp format, root TrueColor masks and advertised minimum request size.
Uses a private 3 MiB stack allocation and fixed 384x256 source; redraw
uses bounded 1..768 each destination and upload strips of at most 16
rows. Larger surfaces are cleared; resizing back preserves phase.
The frame is generated from R30-A native components, not a static image.
Left click advances Q16 phase by 16384, wraps after 65536; right click
or WM_DELETE_WINDOW closes. Exposure and configure redraw without phase
change. Startup cookie/setup and each draw have 3-second absolute
deadlines; event readiness waits in 5-second slices, then exact event
framing takes at most 3 seconds. Idle server reply heartbeat and timed
animation scheduling are not implemented in this app; no reconnect.
Exit 0 close, 1 invalid invocation/cookie length, 3 I/O or protocol,
4 transfer timeout. Disconnection releases process and display resources
when no other copy of connection is retained.

## Qualification

19 actual authenticated Xorg lab groups include exact full-frame pixel
comparison at five phase changes, three window sizes, oversized clear
and restoration, exposure, close, standard WM_DELETE_WINDOW and server
termination. Seven synthetic startup groups test non-socket, malformed
setup and partial response timeout. Component evidence includes 2,008
resize, 2,007 header, 21 stream cases and ten exact old executable rebuilds.
Total **4,072 new cases/groups**, plus fresh 88,290 R30-A cases = 92,362
combined. Existing R30-A native frame executable and nine earlier
canonical SDK examples rebuild byte-identically under the extended catalog.
`sh r30b/verify.sh` recreates binaries, compares source/artifact hashes,
then repeats prior and current tests including actual Xorg.

The cloud permits private TCP and real Xorg but denies AF_UNIX socket
creation; no XWayland/Wayland compositor executable is available.
Native Wayland wire protocol is not implemented here. This is not
physical desktop, XWayland, Wayland, GPU, accessibility or live animation
certification. Do not advance the full 14-gate numerator from this
subgate. The next independent SDK gate (typography/text) can proceed
without blocking on unavailable display compatibility qualification.
