# PZ LogCount — frozen unseen application brief
A single Linux x86-64 executable reads a byte stream from stdin until EOF. No arguments. Classify each record delimited by LF, including final nonempty unterminated record. Empty LF-delimited lines count as other. Literal case-sensitive prefixes "INFO ", "WARN ", "ERROR " classify; any other prefix (including binary/NUL) counts other. No CR stripping needed because only leading bytes are examined. Read in bounded chunks and retain partial prefix state across boundaries. No unbounded line allocation. Output exactly four decimal unsigned counters in order:
info=N LF
warn=N LF
error=N LF
other=N LF
No output on input/read failure; return nonzero for invalid arguments, read/write failure or counter overflow. Retry interrupted reads/writes; no network, file modification or library dependencies.

After v1 passes, implement genuine maintenance request v2: recognize literal "DEBUG " independently, insert "debug=N LF" before other, preserve all existing behavior and line classification. Compare both version artifacts, run the v1 regression corpus against appropriately transformed v2 expected results, new DEBUG tests, C -O0/-O3 size/time/functional comparison. No existing application binary or source reused.
