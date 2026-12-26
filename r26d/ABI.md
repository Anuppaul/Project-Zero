# Native SDK Unicode text ABI v1
Linux x86-64 SysV, component ID 106, ABI version 1, RX, 16-byte alignment.

`i64 utf8_count(const void *bytes, u64 length)`

Returns the count of Unicode scalar values on strictly valid UTF-8, including
embedded NUL and noncharacters; returns -84 (EILSEQ) for malformed byte
sequences, -22 (EINVAL) for numeric length >65536, null nonempty pointer or
unsigned pointer-plus-length overflow. Empty input returns zero without a
memory access. The caller must supply a stable readable mapped span; numeric
bounds are not a memory safety or pointer authorization guarantee. The
routine does not modify input, allocate memory, call the kernel, or use a
library. Only caller-saved registers are used.

This counts scalar values, not grapheme clusters, display columns or UTF-16
code units. No normalization, shaping, bidi, locale or case-folding claim.

## Independent textcount fixture

No command-line arguments. Read stdin to EOF (0–65536 bytes); emit exactly
eight bytes little-endian signed result, including -84 for invalid UTF-8.
Exit 1 on extra arguments, 2 on oversized input, 3 on I/O failure; errors
emit no success result (a failing output can be partially written).
The fixture links IDs 100, 101 and 106 through the frozen selector and uses
a trailing writable BSS buffer. It has no runtime language or shared library.
