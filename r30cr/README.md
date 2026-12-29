# R30-C-R — Native explicit bidi levels, overrides, isolates and X9 masks

Bounded Linux x86-64 SysV UAX #9 stage, Unicode 15.1 data from R30-C-Q.
Literal machine bytes, no compiler/assembler or Unicode library in the
new runtime; Python is only byte packing, relocation and testing.
The 96-entry catalog preserves all prior 94 byte-for-byte.

| ID | Kind | ABI |
| --- | --- | --- |
| 189 | RX | `explicit(classes, count, paragraph_level, output, capacity, reserved=0) -> int64` |
| 190 | RX | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

Classes use the 23 IDs documented in R30-C-Q. Count and UTF-8 length
are bounded to 1,024; paragraph level is 0 or 1, mode is 0 LTR/1 RTL/2
auto. The fixed immutable Unicode asset is exactly 28,384 readable
bytes, pinned by the catalog. A B class is accepted only as the final
scalar. Input spans must be readable and output spans writable.
Capacity is in records, maximum 1,024; null output + zero capacity
queries the required count while still validating. Result is record
count or negative errno: invalid -22, insufficient capacity -28,
UTF-8 decoder errors propagated. Output is staged until every scalar
or class is valid; input/output aliasing is supported for valid spans.
No output bytes written on rejection.

Four-byte records in logical scalar order:

- byte 0 original bidi class (needed for later isolating runs);
- byte 1 type after explicit override (original for X9 removals);
- byte 2 explicit level (0–125), or 255 for X9 removal;
- byte 3 flags: bit 0 removal, bit 1 FSI resolved to RTL, others zero.

This is X1–X9 (X9 represented by marked records, not deletion).
The status stack tracks override, embedding level and directional
isolate status; independent overflow isolate/embedding counts and
valid-isolate count implement PDF/PDI unwind. FSI scans its own
first-strong content, excluding nested isolates. Exact explicit level
and type outputs are tested against a separate Python semantic stack
oracle, plus hand-derived boundary cases. Official Unicode test fields
contain **final** levels, not intermediate X levels: only their X9
removal mask, and CharacterTest paragraph field indirectly via the
UTF-8 wrapper, are compared in this milestone. The remaining final
level and reorder claims are deliberately deferred. X10 isolating run
sequences, weak/neutral/implicit resolution, full P1 segmentation,
visual order, RTL shaping/editing, IME, Wayland and accessibility open.

CLI consumes one mode byte plus UTF-8 from stdin; outputs packed
records. Exit 1 usage, 2 refused, 3 I/O failure.

```sh
printf '\002A\327\220' | ./r30cr/fixtures/bidi-explicit | od -An -tu1
sh r30cr/verify.sh
```

Official Unicode 15.1 BidiCharacterTest fields 0–3 and BidiTest class
sequences/mode masks/@Levels are normalized and included under source/
with original SHA-256 pins and Unicode license. [Evidence](components.json).
No frozen-release, production, physical or full acceptance promotion.
