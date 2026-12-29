# R30-C-S — Native isolating run sequences and sos/eos

Bounded Linux x86-64 SysV Unicode 15.1 X10/BD13 subgate. Literal
machine bytes; Python only packs bytes/layout and verifies. Existing
native SDK links the executable. 98 genuine catalog entries; all 96
prior entries preserved.

| ID | Kind | ABI |
| --- | --- | --- |
| 191 | RX | `sequences(explicit_records, count, paragraph_level, output, capacity, reserved=0) -> int64` |
| 192 | RX | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

The input is R30-C-R's four-byte X1–X9 logical-scalar record array;
native re-execution of ID 189 compares every byte before constructing
the sequence graph. It refuses inconsistent records (not intended
as cryptographic origin authentication). The wrapper resolves
paragraph level and strict UTF-8 through prior verified native
components; asset is the fixed pinned 28,384-byte read-only table.
Count and UTF-8 length are bounded to 1,024. Paragraph level 0/1;
mode 0 LTR/1 RTL/2 auto. Capacity is in 8-byte records, max 1,024.
Null output + zero capacity queries count while still validating.
Input must be readable, output writable; pointer span arithmetic
checked, input/output alias allowed for valid spans. A B class
must be terminal. Results staged until all validation completes;
error -22 invalid, -28 insufficient capacity; UTF-8 decoder
negative errors propagated.

One 8-byte little-endian record per original logical scalar:
- u16 sequence-head original index (65535 removed);
- u16 next original index within the same sequence (65535 tail/removed);
- u8 sos and u8 eos (0 L, 1 R; 255 removed);
- u8 explicit embedding level (255 removed);
- u8 flags (1 removed, 2 head, 4 tail, bitwise combined).

Head/next preserve original logical scalar indices, so later rule
engines can traverse each sequence without moving source text. X9
removals neither split level runs nor contribute boundary context.
Pairing uses original isolate initiator and PDI classes, even when
explicit overrides changed their working types. The native engine
links consecutive retained scalars of equal level and bridges a
run-ending isolate to matching PDI, then derives sos/eos using
neighboring retained levels and paragraph fallback. Unmatched
run-ending isolates use paragraph-level eos context. Sequence order
is logical head order. No final bidi levels or visual reordering
are claimed.

CLI consumes a mode byte and UTF-8, returns packed records. Exit
1 usage, 2 refused, 3 I/O failure.

```sh
printf '\002A\342\201\247\327\220\342\201\251B' | ./r30cs/fixtures/bidi-sequences | od -An -tu1
sh r30cs/verify.sh
```

Evidence: independent group-by-level-run oracle against native
per-scalar next graph; all prior official Unicode 15.1 corpus
inputs from R30-C-R used, with official X9 masks checked. Official
files do not contain intermediate sequence graphs; these are
compared to the separate oracle, not claimed as official X10
conformance vectors. [Results](components.json). W/N/I/L stages,
full P1, final reordering, RTL shaping/editing, accessibility,
IME and Wayland remain open; no frozen or production gate
promotion.
