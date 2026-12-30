# R30-B · Native Wayland surface lab

The Linux x86-64 consumer `wayland-surface` accepts a dedicated connected Wayland AF_UNIX stream as FD 3. It reads the registry at runtime, binds wl_compositor and wl_shm version 1, creates a surface and transfers a shared memfd with SCM_RIGHTS. It uses SDK 118 to paint XRGB8888 frames and 243 for stream I/O. A callback and a buffer release must both arrive before reuse of the backing storage. The process destroys each buffer, destroys its pool and surface, waits for a display sync, unmaps the storage and closes the stream. Per-call socket timeouts are one second. The lab limits inbound events to 256 and event size to 512 bytes.

## ABI v1

System V AMD64. Scalar inputs are u32 unless specified. The caller supplies valid mapped spans, live descriptors and identifiers allocated in the current session. Invalid argument checks return -22.

| ID | Inputs in order | Result |
|---|---|---|
| 277 | socket FD, wl_shm ID, pool ID, file FD, byte size 1–4,194,304 | Sends create_pool with the FD and returns the sendmsg byte count or negative errno. Require 16. Close the session after a short transfer. |
| 278 | pointer to one registry.global event, u64 byte count | Recognized global name in the low 32 bits with tag 1 for compositor or 2 for shm in the high bits. Zero indicates another interface. |
| 279 | writable 96-byte span, pool ID, surface ID, new buffer ID, width, height | Writes 96 wire bytes for buffer creation at pool offset 0, attach, full damage, frame callback and commit. Width and height are each 1–1024. Reserve callback ID immediately after buffer ID and supply a pool of at least width × height × 4 bytes. |

## Evidence and limits

Run `python3 -B r30next/test_display.py FIXTURE_DIRECTORY`. The external headless compositor uses the installed libwayland-server.so.0 to dispatch actual protocol requests and inspect the received shared-memory buffer. The client is a standalone native ELF. The checks cover 54 announcements, truncated announcements, a descriptor transfer, 1,024 batch layouts, 22,272 independent pixel comparisons over 80×48, 128×72 and a differently colored 128×72 redraw, one explicit surface teardown and six disconnect or malformed protocol cases.

This verifies the Wayland core surface and client-driven buffer resizing on a dedicated headless compositor. No physical presentation, desktop shell role, compositor-driven xdg-shell configuration, or XWayland interoperability is established by this test.
