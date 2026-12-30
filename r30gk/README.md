# R30-G through R30-K · Native SDK

![Xorg motion window](motion.png)
![Native paint output](paint.png)

Run `sh r30gk/verify.sh` at repository root in the R30-F Linux x86-64 lab with OpenSSL 3, its CLI, the Debian CA store and Python 3. The script runs prior verification, rebuilds the [catalog](fixtures/extended.pzc) and five ELFs, checks the [inventory](inventory.txt), executes the native entries and compares both images. See [evidence](../research/R30-G-K.md).

The ELF code and callable entries consist of literal x86-64 bytes with relative fixups. The external scripts pack data, test native execution and provide local peers. Existing SDK tools select records and inspect the linked ELFs. All entries below use SysV AMD64 ABI v1, returning i64 with negative errors. Buffers must be mapped for the supplied size, stable and writable for output. Scalar coordinates and counts are u32 unless stated otherwise. Sizes for spans are u64. The caller owns all supplied descriptors, buffers and provider tables.

## G · Motion

- 225 takes a zero-initialized 32-byte record, operation, monotonic u64 nanoseconds, duration and period in u32 nanoseconds. The record holds u64 start and next, u32 duration and period, then u64 last tick. Arm or retarget with operation 1. Poll with 0 for Q16 progress from 0 to 65536 or 65537 for no frame. Operation 2 cancels and returns 65538. A zero next deadline indicates idle. Late polls skip missed intervals.
- 226 takes two u32 endpoints and a Q16 weight through 65536. Returns the floor of their weighted mean.
- `motion-window` uses the prior X11 socket contract on FD 3 with a 16-byte cookie on stdin. Click or use Left, Right and Space. It redraws one 560 by 24 strip for changes on a fixed canvas, using 116 for smooth easing.

## H · Raster effects

- 227 takes signed x and y offsets in eighth pixels within ±8192, outer radius 1–8192 and smaller inner radius. Returns coverage 0–256 from 16 subpixel samples. Zero inner radius fills the disc.
- 228 takes a pointer to three rows of three u16 coverage samples and a 6–4096 byte stride. Returns rounded box blur.
- 229 takes a square RGBX image pointer, side 1–1024, x, y and transform bits 1 transpose, 2 reflect X, 4 reflect Y, in order. Returns one nearest pixel. Asset 230 is an 8 by 8 read-only tile.
- `paint` writes 256 by 192 RGBX to stdout, composing a shadow, annular stroke, transformed texture and disc with 115. No general path or arbitrary-angle transform claim.

## I · Library

- 231 takes a UTF-8 pointer and byte length. Returns the next scalar with consumed length in the upper 32 bits.
- 232 sums a u32 array given pointer and element count up to 1,048,576. Entry 233 inserts a value in a caller-maintained sorted unique u32 array given pointer, count, capacity up to 65536 and value. It returns the new count or -28 when full.
- 234 copies destination, source, byte count with overlap. Entry 236 finds the first byte given pointer, byte count and byte value, returning length if absent. Limit 1 MiB.
- 235 takes buffer, size, value and mode. Mode 0 writes a canonical unsigned u32 varint with five bytes available. Mode 1 decodes, returning value with length in the upper 32 bits.
- `text-index` accepts up to 1024 UTF-8 bytes and emits little-endian first LF offset or size, unique count, u64 sum of unique scalars and their ordered varints.

## J · Private snapshots

- 237 validates one NUL-terminated ASCII leaf of 1–63 letters, digits, hyphens, underscores or noninitial dots. Returns length.
- 238 takes directory FD, operation, leaf or enumeration buffer, and capacity for enumeration. Operations 0–5 open a child directory, open a regular file, enumerate Linux dirents, unlink a leaf, make a directory or remove a directory. Opened descriptors belong to the caller. Walk by repeating 0. Enumeration takes 24–65536 bytes.
- 239 takes directory FD, leaf, byte pointer and size through 65536. Uses an exclusive .pz-stage, fsync, same-directory rename and directory fsync. A -4096 result means rename succeeded but directory sync failed. Reconcile the destination before retrying. Entry 240 takes the directory FD, removes abandoned staging and syncs. Only use a private single-writer directory with no untrusted changes. Never recover during a live write.
- `snapshot` takes the directory on FD 3 and stdin S plus bytes to save index.bin, R to recover or L to list.

## K · IPv4 client

- 241 takes IPv4 bytes in network order, host-order port and TCP 1 or UDP 2. Returns connected FD with two-second per-operation socket timeouts. Caller sets overall deadlines. Entry 242 takes a connected UDP FD, uncompressed DNS wire name and size 3–255. Supports one matching A/IN response with a compressed owner pointer. Returns IPv4 bytes. `net-query` takes a little-endian port and wire name, uses a loopback resolver and returns four bytes.
- 243 takes FD, buffer, size through 65536 and mode 0 send, 1 receive exact or 2 receive to EOF with one spare byte. Entry 244 takes response and size, accepting HTTP/1.1 200 OK with one Content-Length header and exact body. Returns body length.
- 245 takes an OpenSSL 3 function table, connected FD, DNS hostname, trust file, response buffer and capacity 64–65536. GET / requires SNI, peer verification, hostname match, exact framing and TLS close notification. Returns body length. Discard output on error. Use a clean provider error queue and handle SIGPIPE.
- 246 takes an OpenSSL encoding and digest table, connected FD, payload, length 1–125, 125-byte output and host authority. Performs a WebSocket upgrade, one masked binary send, one unfragmented binary receive and normal close. Returns received length. Exact handshake header order and provider table order are in [network tests](network_test.py). Use trusted provider pointers only.

The network profile uses controlled local peers. General DNS recursion, arbitrary HTTP headers, chunked transfer, persistent streams, fragmented WebSockets, WSS and public network interoperability remain outside this evidence.
