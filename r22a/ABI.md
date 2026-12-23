# R22-A · Loopback socket component ABI v1 (prototype)

Linux x86-64 System V function-call ABI; fixed shared component is the
673-byte suffix beginning at `parse` in both native ELF files (identical
SHA-256 71639f7e2881e03298dc1cddd5afd6c8c7618f695d62a13ace003fd748adfd97).
The version and offsets are documented, not a final SDK/linker integration.
The two .map files give file offsets for the RX mapping. Calls are
position-independent within that component. No shared runtime dependency.
All pointers/spans must be valid and suitably bounded by caller; functions
are synchronous and use caller-owned storage, preserve SysV nonvolatile
registers, no global mutable state. Only the low 32-bit return is specified
where the contract says int; do not sign-extend from RAX implicitly.

| Entry | Args (SysV) | Result |
|---|---|---|
| parse | RDI NUL-terminated decimal ASCII port | int 1024–65535, -1 invalid |
| open | EDI validated host-order port, ESI 0 connect / 1 bind+listen | int owned fd, -1 failure |
| timeouts | EDI borrowed socket fd | int 0 or negative kernel status |
| fill | EDI borrowed fd, RSI writable span, RDX byte count | int 0 complete, -1 failure/early EOF |
| write | EDI borrowed fd, RSI readable span, RDX byte count | int 0 complete, -1 failure |
| send | EDI borrowed socket fd, RSI readable span, RDX byte count | int 0 complete, -1 failure; MSG_NOSIGNAL |
| eof | EDI borrowed fd, RSI 1 writable scratch byte | int 0 EOF, -1 byte/error (may consume byte) |
| collect | EDI borrowed fd, RSI writable span, RDX capacity (1–INT_MAX) | int size on EOF strictly below capacity, -1 full/error |
| digest | RDI readable span, ESI uint32 byte count | RAX FNV-1a-64 |

open sets CLOEXEC, binds/connects only to 127.0.0.1, sets send/receive
timeouts of 1 second each, closes its owned fd on failure. It does not
accept or authenticate a peer. Caller owns successful descriptor and
closes it. open expects a validated port. Accepted sockets explicitly
set timeouts. Read/write/send retry EINTR and short positive transfers;
no deterministic EINTR injection result. fill/send/write allow zero-length
spans. Failure may consume/emit a prefix; no retry from initial offset
unless caller can reconstruct transaction. Socket send suppresses SIGPIPE,
but write to ordinary fd does not. A one-second socket inactivity timeout
is not a total deadline and stdin/stdout may block. CLI exits after one
request, relying on process exit for closing fds. The listener backlog is 1.

## Wire protocol v1 (no magic/version field)

This specification is frozen as a v1 research protocol, not negotiated.
Client sends exactly uint32 length in big-endian, that many raw bytes
(0–4096), then write-half-closes. Server waits for EOF, rejects size,
truncation or extra bytes, computes FNV-1a-64 over payload and sends
exactly 12 bytes: same big-endian length then big-endian 64-bit digest.
Server closes socket. Client validates length, digest, EOF, then emits
those 12 bytes to stdout; no partial success on invalid network responses.
Server emits ASCII READY followed by LF only after listening. Both CLI
tools return 0 success or 1 ordinary failure; signals may terminate them.

Untrusted local processes can race or impersonate either peer; no
authentication, confidentiality or cryptographic integrity. FNV is
noncryptographic. No remote network, DNS, IPv6, TLS, async/multiplexing,
persistent connections, negotiated protocol version or whole-transaction
deadline. Do not expose by proxy or as an untrusted-production service.
