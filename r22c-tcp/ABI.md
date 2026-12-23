# R22-C-TCP — strict versioned local transport

Linux x86-64 static ELF. The R22-A and R22-B binaries/wire remain separately
available. This TCP variant has deliberately incompatible wire, without negotiation
or automatic downgrade.

## Wire v1 (all lengths and digests big-endian)

| Offset | Length | Request | Response |
|---:|---:|---|---|
| 0 | 4 | ASCII PZTX | ASCII PZTX |
| 4 | 1 | 1 (version) | 1 (version) |
| 5 | 1 | 1 (request) | 2 (response) |
| 6 | 2 | 0 (reserved) | 0 (reserved) |
| 8 | 4 | payload length 0–4096 | identical payload length |
| 12 | variable | exact payload | exactly 8-byte FNV-1a uint64 |

Each direction must terminate by EOF (write-half-close is sufficient).
The response is emitted after complete valid request and EOF. A client
prints only the 12-byte length/digest record after checking exact header,
length, digest and EOF; nothing is printed on protocol failure. Server
prints READY + LF after listening, exit 0 only for a completed response.
Ordinary failure status 1 (signal termination possible). TCP ephemeral
client source port; server accepts validated decimal port 1024–65535.

## Peer policy and trust boundary

Listen/connect restricted to exactly IPv4 127.0.0.1. After obtaining a
socket, each endpoint uses Linux getpeername and rejects syscall failure,
sockaddr length other than 16, family other than AF_INET, or any IP other
than 127.0.0.1 (including other 127/8 aliases). No application-supplied
identity field can bypass this test. Remote/non-loopback access is not
supported. Listener accepts one peer; an invalid peer terminates this
one-shot transaction. No fallback to legacy wire or other protocol.

**Local is not authenticated.** Any local process with permitted socket
access can impersonate a server or send valid requests. FNV-1a is an
unkeyed consistency check, not a MAC, cryptographic hash or proof of
identity. No secrets, confidentiality, authorization, replay protection,
TLS or resistance to local denial of service are provided. Do not use for
privileged operations. A future explicit identity mechanism is required
before any privileged/remote production endpoint.

## Deadline and private native entries

R22-B's one monotonic second network budget stays unchanged (accept,
connect, partial I/O and EOF). Peer check runs within this budget before
the next checked span; local stdin/stdout still outside it. Scheduler
delays are possible; no hard real-time guarantee or peer rollback.
The static ELF uses a caller-owned 8192-byte stack workspace and private
deadline at RBX+0x1038. Most R22-B private code is reused unchanged.
New helper `peer(edi fd) -> eax 0/-1` borrows its fd, preserves callee-saved
registers, uses a 24-byte stack scratch and the getpeername syscall.
It is position-independent within these images and 88 identical bytes
including the branch to the existing failure return. Label offsets are
inspection aids only, not a stable SDK ABI. No public ABI replacement.
