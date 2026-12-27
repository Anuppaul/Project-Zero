# R28-AR independent outcome verification ABI

`outcome-verify.elf name token raw-wait-status`

- Name and token must match R28-AQ canonical name grammar (1..64 ASCII
  safe basename, first character alphanumeric) and exactly 64 lowercase
  hexadecimal token characters.
- Raw wait status: canonical unsigned decimal 0..65535 (zero alone or
  no leading zeros), obtained from the observed producer via Linux
  waitpid. It is not the shell exit code; for normal exit 8, use 2048.
  Normal exit must match record status exactly as `status << 8`.
  Signals, stopped/continued, unsupported producer statuses and
  delivery-failure status 14 cannot admit a receipt.
- FD4 and FD5: distinct readable directory authorities, R28-AQ owner/
  permission checks. Compare dev/inode with record and recheck before
  output; directory rename preserving inode remains admissible.
- FD0: blocking readable regular file or pipe/FIFO; exactly 208 bytes
  followed by EOF, reject trailing data including delayed trailing bytes.
  FD1: blocking writable pipe/FIFO only. No sockets/devices/regular
  output, no borrowed flag changes. Close unrelated descriptors.
  Ignore SIGPIPE; synchronous reads/writes have no hard timeout.

Independent parser validates magic, version, size, reserved fields,
SHA-256 of bytes 0..175, canonical name grammar and zero padding,
distinct directory identities, supported status 0/3/8/9/12/13 and
exact phase semantics from R28-AQ. Status 8 admits only nine ordered
prefix patterns: each of four sync failure boundaries, each of four
post-sync check failure boundaries, and terminal reread/check failure
after all four checked. Reject rehashed impossible combinations.

On consistency, one bounded canonical JSON line:
```json
{"verification":"consistent","status":8,"admitted":1,"attempted":4,"completed":4,"checked":4,"final":0,"name":"bundle","token":"<64 lowercase hex>","record_body_sha256":"<64 lowercase hex>"}
```
The digest is the verified SHA-256 commitment of the **176-byte body**,
not a hash of the entire 208-byte record. Directory identities are
verified against caller FD4/FD5 but not duplicated in JSON. Output
failure can expose a prefix; require full canonical line, EOF and
matching verifier exit code.

| Exit | Meaning |
|---:|---|
| 0 | Consistent success record and matching observed raw status |
| 10 | Consistent non-success record and matching observed raw status |
| 1 | Invalid usage, descriptor or directory admission |
| 3 | I/O failure (including output write) |
| 9 | Malformed framing, digest, grammar or impossible status/phase tuple |
| 13 | Expectation/directory/raw wait status mismatch |

No target content lookup, recovery, fsync or flock. This is historical
consistency checking, not proof of current target state or a child
supervisor. Caller supplies raw status; verifier checks it but cannot
establish its origin. An attacker able to forge both unkeyed record and
caller expectations can construct consistent data. No authenticated
provenance, one-time execution, durability or external acceptance.
