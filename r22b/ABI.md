# R22-B — private deadline context, frozen R22-A wire compatibility

Linux x86-64 static ELF, no external shared libraries. R22-A's public
prototype entries and hashes are preserved in r22a; R22-B is a separate
app build, **not** a drop-in replacement for those entry addresses.

Same one-shot protocol: client sends BE uint32 length (0–4096), payload,
write-half-close. Server returns exactly BE uint32 length and BE FNV-1a
uint64, then closes. Client requires exact response and EOF before stdout.
Server listens only on 127.0.0.1 validated decimal port 1024–65535,
backlog 1, prints READY followed by LF after bind/listen.
Ordinary status 0 success / 1 failure; signal termination possible.

## Absolute budget

One fixed 1,000,000,000 ns monotonic interval. Client starts after collecting
stdin and computing expected response, immediately before opening the socket.
Server starts after listen, immediately before writing READY, and includes
waiting for a peer. Local stdin/stdout blocking is not bounded by the
network deadline; elapsed writing READY does consume its network budget.

Socket and accepted socket are SOCK_NONBLOCK | SOCK_CLOEXEC. EINPROGRESS
(and interrupted connect) waits for writable and verifies SO_ERROR.
EAGAIN on send/read/accept waits with poll; timeout is rounded up to a
millisecond from remaining monotonic nanos. EINTR retries recompute
remaining. Before each transfer/accept and after successful exact span or
EOF, the monotonic deadline is checked. No positive network completion
after a failed time check. A scheduling delay can delay process exit;
this is not a hard real-time or cancellation guarantee. Send may expose
a prefix before a later failure, and a response may be sent immediately
before timeout; no rollback of bytes or peer action is promised.

## Private native functions

The app holds RBX pointing at an 8192-byte caller stack workspace; deadline
uint64 at RBX+0x1038. The labels in .map are inspection aids, not a stable SDK
ABI. parse/write/collect/digest retain their original argument convention.
start/remaining/wait/open/accept/fill/send/eof are private: start initializes
the context, remaining returns positive signed nanos or -1; wait takes fd
and poll events, returns int 0/-1; span wrappers retain original fd/pointer/
length but additionally depend on the initialized RBX context. open and
accept return owned fd or -1; process exit releases handles; open closes its
new fd on failure. Existing R22-A separately callable functions untouched.
No protocol version field, peer identity, trust policy, TLS, remote host,
multiplexing, persistent connection, production or OS support is claimed.
