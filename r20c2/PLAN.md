# R20-C completion protocol

Base main: 2a8779b756f35fbf1308f47606113fc6910726c5 (R20-C1).
Preserve all existing artifacts. New app: stream audit, stdin only, one
record `bytes LF words crc32\n` (decimal counts and lowercase 8-digit hex CRC).
No arguments; read or output error returns 1, no output on input error.
Use a single reader, explicit aggregate context, existing CRC and stats ABI.
Optimize optional POPCNT dispatch while retaining the exact C1 algorithm on
unsupported CPUs; measure rather than assume improvement. Compare C1, R20-B,
C scalar -O2, C scalar -O3 -march=native, and equivalent hand-vectorized C.
Use matched inputs (empty, random, text, whitespace, single word), rotate
launch ordering, validate all output, retain raw wall and child CPU data.
Test exhaustive masks, guarded buffer bounds, overflow, split and error paths,
native ABI fixture, and forced fallback. No compilation for native artifacts.
Report mixed results honestly, including relative to optimized C.
