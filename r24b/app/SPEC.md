# ByteAudit — frozen v1 specification
Linux x86-64 stdin filter, no arguments. Read raw bytes to EOF (blocking), using bounded buffer independent of total size. Print exactly four ASCII decimal lines in order: bytes=N, lf=N, nul=N, high=N. Count total bytes, LF (0x0a), NUL (0x00), and bytes >=128. Empty input returns zeros; arbitrary bytes and chunk boundaries do not affect results. Unsigned 64-bit counters; fail nonzero with no fabricated successful report on read errors or overflow; report write failures nonzero. No external libraries or filesystem writes.

## v2 maintenance request (after v1 acceptance)
After 368 v1 case groups passed over the actual MCP workflow, add fifth line cr=N counting carriage returns (0x0d). Preserve all v1 fields and semantics, no new dependencies or arguments. Save v2 as a separate digest-addressed artifact; v1 must remain byte-identical.
