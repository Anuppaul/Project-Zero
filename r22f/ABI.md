# R22-F experimental nonblocking server progress ABI
Linux x86-64, System V, position-independent engine.bin. Caller supplies aligned writable 128-byte state, distinct readable/writable body buffer >= 1 MiB, exclusive connected AF_UNIX stream fd>=3, exact R22-D1 SDK base loaded via R22-D2. SDK init and pinned internal clock adapter retain peer credentials, vDSO/syscall fallback and absolute one-second budget. State/buffer/sdk must be valid and nonoverlapping; no concurrent use of a state, no external manipulation/reuse of fd or state. This is not memory isolation from hostile in-process code. Caller closes fd; initialization may change descriptor flags per v1 contract.

| Offset | Field |
|---:|---|
|0..31|R22-D v1 context|
|32|uint32 phase: 0 header, 1 body, 2 EOF, 3 receipt, 4 shutdown, 5 done, 6 failed|
|36|uint32 offset within phase|
|40|uint64 declared body length (<=1 MiB)|
|48|uint64 running FNV-1a digest|
|56|body pointer|
|64..87|header/receipt bytes|
|88|one-byte EOF scratch|
|89..127|reserved|

engine.init(state,sdk_base,int fd,buffer,uint64 capacity) -> 0 or -1. Valid input initializes state, checks same-UID kernel peer identity and adopts fd using original SDK init. On rejected descriptor phase=6. Invalid pointer/capacity returns -1 without accessing state (valid writable pointers are a caller contract).
engine.step(state,sdk_base,int ready) -> phase 0..6 (6 for invalid state). Terminal state idempotent. Check absolute monotonic budget even if ready=0; if ready!=0 perform at most one nonblocking read/send/shutdown syscall, max 4096 payload bytes, then check budget again. EINTR/EAGAIN remain pending; exact frame/header/body/EOF/receipt required, partial offsets kept. FNV updated per received chunk. On failure invalidate context header and phase=6. In phase 5 body is valid and receipt sent with write-half shutdown; phase 6 body must not be exposed.
Standalone mux server CLI: 1..16 distinct inherited decimal fd arguments (3..INT_MAX), automatic native bootstrap, one process. poll active descriptors for phase-specific readiness, scan all active states including nonready on each wake/10 ms tick, close terminal descriptor. Output after all sessions terminal in input order: 24-byte LE record (u32 zero-based index, u32 status 0 success/1 failure, u64 length, u64 FNV digest), followed by exact validated body only on success. Error records zero length/digest. Exit 0 all success; 1 failed session/invalid args/local output failure; 2 bootstrap/global setup/poll failure. PZE1 wire compatible with R22-E, but local output delayed until all network sessions finish. Receipt means validated in memory not output/persistence; check both statuses. No local output I/O within networking loop. Poll deadline precision depends on scheduling; expired data cannot be accepted by progress step. Broker and kernel trust limitations remain.
