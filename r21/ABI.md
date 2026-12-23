# R21 framed-record ABI v1

System V AMD64 on Linux for current host testing. Native components use
caller-supplied file descriptors and context pointers. All registers required
by SysV are preserved; no shared mutable global state. All I/O descriptors
remain borrowed, not closed. Functions are synchronous.

| Entry | Arguments | Result |
|---|---|---|
| .iR | EDI fd, RSI writable buffer, RDX length | RAX total obtained (up to length), 0 for EOF/zero length, -1 error |
| .iW | EDI fd, RSI readable buffer, RDX length | EAX 0 complete, 1 error |
| .rP | EDI raw input fd, ESI record output fd | EAX 0 complete, 1 failure |
| .rV | EDI record input fd, RSI callback, RDX context | EAX 0 complete, 1 failure |

.iR fills until requested length or EOF; .iW writes all bytes. Both retry
EINTR, handle positive short transfers, and reject other errors (including
EAGAIN); .iW rejects a zero-progress write. A nonzero error can follow
partial transfer. Linux may deliver SIGPIPE before a write returns EPIPE.
Pointers and lengths must describe valid accessible memory; callers must
provide sufficient stack (17,440 bytes plus call frames for record operations).
No internal open, close, seek, allocation, synchronization or fsync.

The validator calls a nonnull callback only after a nonempty frame's full
payload, length, sequence and CRC are validated. RDI points to borrowed
read-only data, RSI length 1..16384, RDX original context; callback returns
EAX 0 to continue, nonzero to reject immediately. Buffer lifetime ends on
callback return. Valid prefixes can be delivered before terminal validity
is known. A parser error must not be treated as a committed complete object.
Callbacks may use independent contexts and must obey the normal calling
convention. A null callback is not allowed; use a no-op to validate only.

## Wire format: PZRF v1

All integers little-endian. The byte stream begins with exact magic
`50 5a 52 46 01 00 00 00` (PZRF, version 1, three reserved zero bytes).

Every frame begins with a 16-byte header:

| Offset | Width | Field |
|---|---:|---|
| 0 | 4 | payload length, 0..16384 |
| 4 | 4 | IEEE CRC-32 of the payload |
| 8 | 8 | sequence, starting at 0 and increasing by one |

Positive length is followed by precisely that many payload bytes. A zero
length is the terminal frame and requires CRC=0 and the next sequence.
Immediately after terminal, EOF is required. Empty raw stream encodes
to 24 bytes. Encoder emits full 16 KiB frames except the final data frame
(raw input exactly multiple of 16 KiB has no short data frame). Decoder
accepts any positive frame size in range, so it can read alternate framing
of the same data. Sequence overflow fails. No record can exceed the
bounded buffer. Header flags/version are not negotiated.

CRC-32 is for accidental corruption, not cryptographic authentication.
Sequence and required terminal detect reordered, missing or truncated
frames relative to the supplied headers, not an adversary who recomputes
metadata. This format has no atomic commit, durability, compression,
encryption, random access, global object digest, or recovery journal.
Use immutable validated inputs or a temporary output plus a separately
designed atomic/durable publication mechanism for persistent storage.
