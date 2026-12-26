# Inventory Tally v6 — native bounded display liveness and cancellation

Distinct literal x86-64 revision of [R28-U v5](../r28u/ABI.md). Existing invocation (`fd` or absolute Unix socket pathname), cookie framing, connected stream admission, geometry, keymap, focus, counters, explicit CSV and WM-close semantics are preserved, with the following bounded-liveness additions.

| Phase | Native policy |
|---|---|
| Cookie input | 3 s absolute monotonic deadline until EOF; only zero or exactly 16 raw bytes valid |
| Owned pathname connect | SOCK_NONBLOCK + SOCK_CLOEXEC; EINPROGRESS bounded by 3 s poll and SO_ERROR, no retry on AF_UNIX EAGAIN/backlog or other refusal |
| Initial display startup | Complete setup through valid first keyboard-map reply, 5 s absolute total deadline; also bounded individual send/read framing and map reply |
| Display reads/writes | 3 s absolute per exact frame/send; MSG_DONTWAIT via recvfrom/sendto, no borrowed descriptor flag mutation |
| Redraw | 3 s absolute batch deadline across all drawing requests, not reset on transfer progress |
| Pending keyboard mapping | 3 s from request, checked across unrelated events, dirty updates coalesced |
| Idle/liveness | GetInputFocus core opcode 43 every 5 s after first valid map/last valid heartbeat reply; 3 s reply deadline, including unrelated incoming traffic |
| Explicit CSV | stdout readiness wait 3 s, also subject to outstanding display deadlines; failed readiness or write updates visible failure status, unless active display deadline has expired |

CLOCK_MONOTONIC nanoseconds and ppoll with recomputed relative timeout after EINTR. Absolute deadlines do not slide on partial transfer or unrelated events. Idle event wait is not a failure: wait until next heartbeat due, then send probe and expect its exact sequence. A first event byte starts a bounded remainder read; partial frames cannot hold the event loop indefinitely. Due probes are serviced at event-loop boundaries; an in-flight bounded frame/redraw can delay starting a scheduled probe. One map and one heartbeat reply may be outstanding, distinguished by exact low 16-bit request sequence and bounded reply shape; sequence-window guard prevents 16-bit ambiguity. No inferred successful reconnect, no heartbeat-generated CSV, no unsolicited new focus assignment. Healthy inactive window remains alive.

SIGINT and SIGTERM are explicitly installed/unblocked in the process; native handler exits 130 or 143 respectively (not signal-negative status), without further display or CSV operations. No external cleanup loop, no host signal-mask mutation. SIGPIPE remains ignored. Prior explicit close/own DestroyNotify exit 0, malformed selector/cookie length exit 1, protocol/transport/I/O failure exit 3. New deadline expiration exit 4. Already explicitly initiated export may have partially written bytes; no transactional rollback of external stdout.

Boundaries: exclusive ordinary stdin reader and stable borrowed display descriptor required. Kernel pathname resolution, uninterruptible kernel/driver I/O, noncooperative shared descriptor owners, and scheduler suspension are outside hard real-time guarantees. stdout readiness precedes existing 21-byte write_all; blocking regular-file/device or shared pipe writes after readiness are not guaranteed bounded, though ordinary interruptible waits remain signal-cancellable. Heartbeat probes verify server reply progress, not application correctness or desktop accessibility. Timeouts are fixed, not command-line configurable. No physical/Wayland/actual desktop-WM certification. Actual successful filesystem Unix connection and EINPROGRESS path remain separately unverified because AF_UNIX socket creation is blocked here (R28-U). No new native SDK catalog or runtime dependency.
