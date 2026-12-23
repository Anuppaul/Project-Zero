# PZE1 v1 framed byte transfer
Linux x86-64; inherited connected AF_UNIX SOCK_STREAM descriptor 3..2147483647 (1–10 decimal digits, no sign). Client reads arbitrary stdin until EOF, max 1,048,576 bytes, before network transaction. Server writes body exactly to stdout only after complete valid frame and EOF, before acknowledging. Local input/output may block outside the hard network-clock guarantee; both process statuses must be checked. Client stdout is the 24-byte verified receipt (binary). No persistent storage/durability claim. One transaction per connection and process, broker owns external connection setup. Peer identity policy and absolute one-second budget are unchanged from R22-D; no reinit during transaction. Span lengths at most 4096.

Request (16 byte header + exact body, then client write-half shutdown):
- 0..3 ASCII PZE1
- 4 version 1, 5 type 1, 6..7 reserved zero
- 8..15 little-endian uint64 body length, 0..1,048,576
- Body exactly length bytes; no extra bytes.

Response (24 bytes, server write-half shutdown):
- 0..3 ASCII PZE1
- 4 version 1, 5 type 2, 6..7 reserved zero
- 8..15 little-endian uint64 received length
- 16..23 little-endian uint64 FNV-1a-64 of body (offset basis 14695981039346656037, multiply 1099511628211 mod 2^64 each byte). Noncryptographic receipt, not an authentication code.
- Client validates every field and exact EOF before writing receipt.

Exit 0 success, 1 malformed invocation, source/sink/transfer failure, 2 native bootstrap failure. Native optional argument b requires kernel vDSO; f forces clock syscall; absent automatic. C uses host monotonic clock; only fd argument. Receiver cannot promise rollback of partially failed local output; no output is emitted on malformed/incomplete inbound frame before validation. Client success does not prove durability.
