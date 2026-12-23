# R22-G experimental nonblocking client ABI

Linux x86-64 System V, position-independent engine.bin. Caller supplies aligned writable 128-byte state, valid immutable body pointer readable for declared 0–1 MiB length (nonnull even if empty), exclusive connected AF_UNIX stream descriptor >=3, exact frozen R22-D1 SDK mapping loaded via R22-D2. Context, body and SDK nonoverlapping; no concurrent use of state, external FD reuse, or body mutation until terminal. Caller closes FD; init may change flags per SDK contract. Not isolation from malicious in-process code.

| Offset | Field |
|---:|---|
| 0..31 | R22-D v1 context |
| 32 | uint32 phase: 0 header send, 1 body send, 2 write-half shutdown, 3 receipt read, 4 exact EOF, 5 done, 6 failed |
| 36 | uint32 offset within phase |
| 40 | uint64 declared body length |
| 48 | uint64 running FNV-1a digest |
| 56 | immutable body pointer |
| 64..87 | request/receipt frame bytes |
| 88 | EOF scratch |
| 89..127 | reserved |

- `engine.init(state,sdk_base,int fd,const void *body,uint64 len)` returns 0/-1. Null or length >1 MiB rejected without accessing state. Otherwise resets state; builds request frame, initializes FNV basis, delegates bound peer/deadline init. Rejected FD sets phase 6; always check return value. Body is not read on init.
- `engine.step(state,sdk_base,int ready)` returns phase 0..6 (6 invalid state). Terminal phase idempotent. Deadline checked even if not ready. At most one nonblocking network send/read/shutdown syscall when ready, maximum 4096 body bytes, MSG_NOSIGNAL send; clock check after syscall. EINTR/EAGAIN pending, offset and hash preserved for retry. Hash updated only over returned sent body bytes. Validates full 24-byte receipt magic/version/type/reserved/length/digest and exact EOF; no success at partial receipt or missing EOF. Failure invalidates context header; body remains caller-owned. A returned phase 5 means exact validated receipt in frame; 6 means invalid.
- Progress call neither waits nor performs local I/O. State/body lifetime and integrity are caller contract, not memory safety against arbitrary mutated state. Original broker/peer identity and clock caveats apply. Receipt noncryptographic and not durable.

## Standalone multiplexed client

`client FD [FD ...]` accepts 1–16 distinct unsigned decimal inherited connected FDs from 3 to INT_MAX. Source stdin: for each FD in argument order, little-endian u64 body length then exact body bytes; exact EOF after last body. Before adopting any FD, parse all args and preload all source records. Max 16 MiB bounded anonymous mapping, 128-byte state/session. Local input may block outside network deadline. Invalid/truncated/oversized/trailing local source aborts without sending any request.

Each active state gets one phase-specific progress visit per poll cycle, including not-ready expiry check; POLLOUT phases 0–2, POLLIN 3–4, 10 ms maximum poll wait. Terminal descriptors closed independently; no stdout writes during network loop. After all terminal, ordered 24-byte little-endian results (u32 zero-based index, u32 status 0 success/1 failure, u64 length and FNV digest; failed results both zero). No body bytes on stdout. Exit 0 all success; 1 invalid invocation/source or failed session/local write error; 2 bootstrap/global map/poll failure. Broken stdout pipe may instead cause SIGPIPE. A receipt means validated wire data only, not peer authenticity, storage durability, or successful local output. Exact R22-E/R22-F/R22-F1 PZE1 interoperability, not identical local source/output format to R22-E. No listener or physical Ubuntu acceptance claimed.
