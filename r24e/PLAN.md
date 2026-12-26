# R24-E independent native CSV Profile — frozen plan

Input: stdin only, no arguments, at most 65,536 bytes, strict UTF-8.
Dialect: comma delimiter; LF or CRLF record separator, both accepted;
bare CR outside quotes invalid. Quoted fields can contain delimiters,
LF and CR, double quote escapes as two quotes. A quote is only legal
at field start or as a closing/escaped quote; no trailing whitespace
after closing quote. NUL forbidden; other Unicode scalar values
including noncharacters accepted. Empty input has zero records;
empty physical records contain one empty field; no extra record after
final separator. Missing final separator permitted.

Output: one compact JSON line of unsigned decimal counters, in order:
bytes, rows, fields, empty_fields, quoted_fields, min_columns,
max_columns, ragged_rows (width different from first record).
An empty quoted field counts both empty and quoted. Empty dataset has
all zero counts. No success output on malformed input or other failure
except possible partial write on output failure. Exit 0 success, 1 usage,
2 input too large, 3 I/O/acquisition, 4 invalid UTF-8, 5 lifecycle/cleanup,
6 invalid CSV. Ignore SIGPIPE and report output failure. No writes to
files, no dynamic loader, no source compiler.

Use exact R26-G canonical pin, native SDK IDs 100/101/106/110–114, native
selector/Core and R27-B explicit authoring. Independent oracle compares
Python csv on accepted complete records, plus malformed/boundary cases.
Planned maintenance experiment: v1 intentionally fails to mark an
escaped double quote as content (one literal byte); v2 corrects it.
Reproduce observed defect, exact native forward/inverse patch, keep
v1 as historical defective artifact, execute reviewed v2 only in
ordinary use. Verify actual clean no-library chroot if available,
MCP/CLI acceptance, malformed input, syscall denials, deterministic
artifact hashes. No new C performance comparison.
