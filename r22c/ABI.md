# R22-C wire and process contract (v1)

Linux x86-64, standalone one-shot client/server, not a stable SDK call ABI.
Existing R22-A/B binaries and TCP protocol remain separately available.

| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 4 | ASCII PZ22 |
| 4 | 1 | Major version 1 |
| 5 | 1 | Kind: request 1 or response 2 |
| 6 | 2 | Reserved, exactly zero |
| 8 | 4 | Big-endian original input length, 0–4096 |
| 12 | n or 8 | Request payload or big-endian FNV-1a-64 digest |

Client collects stdin through EOF (maximum 4096), sends request, shuts down
write half; server expects exact request and EOF, responds then closes.
Client requires matching response length, correct digest, exact EOF before
writing a 12-byte result (BE length followed by BE digest) to stdout.
Server emits READY followed by newline before receiving. Exit 0 success,
1 failure; no client protocol result on rejection. Local stdin/stdout may
block; the network budget is one monotonic second, not a hard real-time cap.

Invocation: client/server `--fd FD [PID]` (FD >= 3, PID positive signed
32-bit), or numeric endpoint 1024–65535 [PID] for abstract mode. The latter
uses abstract address NUL + ASCII pz.r22c. + 2-byte BE endpoint (not a
filesystem path). Abstract transport is implemented but not lab-verified.

Both roles require connected AF_UNIX SOCK_STREAM, exactly 12-byte
SO_PEERCRED, positive kernel peer PID and matching effective UID;
optional caller-provided pin must equal credential PID. Check before
application I/O and before inherited fd status changes. F_GETFL/F_SETFL
enable O_NONBLOCK, F_SETFD sets FD_CLOEXEC. The program consumes its fd;
broker must relinquish its duplicate and should not share the open file
description, because O_NONBLOCK is shared. Socketpair credentials describe
the creator (broker), not the child process holding the descriptor.

This is fail-closed local credential policy, not cryptographic
authentication, proof of current fd holder, or remote authorization.
Same-UID peers are trusted unless pinned; PID reuse, credential snapshots,
namespace translation, fd transfer, malicious brokers and privileged users
remain outside this trust model. Cross-UID socket enforcement requires a
host with separate test identities; synthetic policy checks do not replace it.
