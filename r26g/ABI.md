# Text Fingerprint native example ABI v1

Linux x86-64, SysV. No arguments. Consume stdin until EOF, maximum 65536
bytes (one extra byte detects overflow). Input must be strictly valid UTF-8.
On success stdout is exactly 48 bytes: u64 little-endian input byte count,
u64 little-endian Unicode scalar count, then SHA-256 raw 32-byte digest of
the unchanged byte sequence. Empty bytes and embedded NUL are valid; no
Unicode normalization, newline conversion or authentication claim.

Uses exact catalog IDs 1 (SHA-256), 100/101 (I/O), 106 (strict UTF-8),
110–114 (owned memory/FD and lifecycle), linked by frozen native selector.
Acquire RW/NX memory and duplicate borrowed stdin with CLOEXEC; after
processing, stop, release both owned resources, require CLOSED lifecycle,
then emit output. No implicit files; no stdout on rejected input or cleanup
failure. Partial output possible on final write failure. SIGPIPE ignored.

Exit 0 success, 1 argument error, 2 oversized, 3 acquisition/I/O/hash failure,
4 invalid UTF-8, 5 lifecycle/cleanup failure (precedence over earlier errors).
Blocking stdin may wait indefinitely; single-owner records, no concurrency
or external pointer authorization promise. Kernel resource reclamation
after abnormal termination is not graceful cleanup.
