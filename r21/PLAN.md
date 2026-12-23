# R21-A: framed binary records and reusable I/O ABI

Frozen main: c038440143d1bb041b36829fef5aa9ad561b495c.
Implement deterministic streaming pack, verify and unpack for a versioned
binary record format. Use bounded native read/write loops, CRC-32 from R20
and explicit per-call state. No compiler/assembler for native instructions.
Host Linux ABI is a test adapter, not a design requirement for a future OS.
Acceptance: round-trip arbitrary binary inputs including empty and boundary
sizes, reject malformed magic, lengths, checksums, sequence, missing end and
trailing bytes; handle read/write failure, short reads, callback rejection.
Compare native pack and unpack against independently written C baseline with
same format and CRC algorithm. No claims of authentication, atomic storage,
crash recovery, or OS readiness.
