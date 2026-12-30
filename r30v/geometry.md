# ID296 native editing geometry and viewport navigation

Position-independent Linux x86-64 System V function authored as explicit
machine bytes. Python performs external label relocation and verification only.

```
RDI ID295 layout pointer      RSI exact layout bytes
RDX request pointer          RCX request size (80)
R8 result pointer            R9 result bytes (32)
RAX 0 success or -22 invalid
```

The request is little-endian, twelve u32 words followed by four u64 words:

| Offset | Field |
|---:|---|
| 0 | operation: 0 reveal, 1 left, 2 right, 3 up, 4 down, 5 hit, 6 scroll only |
| 4 | current display cursor byte offset |
| 8 | current display anchor byte offset |
| 12 | 0 collapse or 1 extend |
| 16 | desired x in pixels (0–1024 or UINT32_MAX unset) |
| 20 | requested first visible line |
| 24 | visible lines (1–2049) |
| 28 | signed hit x |
| 32 | signed hit y in line units relative to requested first visible line |
| 36 | exact display byte length |
| 40 | current affinity line (0–2048 or UINT32_MAX default) |
| 44 | zero reserved |
| 48 | pointer to authentic ID288 composition state, exactly 2068 bytes |
| 56 | pointer to pinned ID135 grapheme function |
| 64 | pointer to pinned immutable ID133 grapheme data |
| 72 | ID133 data extent, exactly 15656 |

Result is eight little-endian u32 values: selected cursor, anchor, desired x,
clamped first visible line, selected x, selected line, signed viewport line
(selected line minus first visible line), affinity line (same as selected line).
Caller supplies mapped stable inputs and writable output, and a stack with
45064 bytes plus normal callback overhead. Result cannot overlap direct layout,
request, state or property table. Arbitrary mapped addresses are not authenticated.
Input layout and composition state are the matching authentic ID293/295/288
outputs of the same validated editor transaction; the component additionally
checks extents, header, line and group consistency, source spans, glyph count,
origins, flags, final and hard-break semantics and direct-input overlap.

For an empty preedit, the component obtains UAX #29 grapheme stops from pinned
ID135 over the committed UTF-8. An indivisible shaping group may encompass more
than one grapheme; a legal boundary within the group gets proportional pixel
geometry matching ID295. A soft wrap duplicates the boundary as two visual
rows, allowing continuation-line or preceding-line affinity. Default affinity
is the last matching row. The LF marker's x0 is its caret-before position;
after LF belongs to the next line. Left/right traverse visual boundary rows;
when not extending a selection, they collapse the nonempty selection to its
left/right logical endpoint. Up/down selects the nearest x on the adjacent
line (tie is earlier boundary), preserving desired x across short rows. Hit
tests clamp signed pointer offset to the actual document line range and choose
nearest x (ties earlier); input scroll should be the previously returned clamp.
A scroll-only request leaves the caret/anchor unchanged and permits it to be
outside the viewport. Other operations reveal the selected row with minimum
scroll motion. Left/right and hit reset desired x; vertical movement preserves
it, while reveal and scroll keep the supplied desired value. The caller resets
desired x on other edit actions as appropriate.

When preedit is nonempty, only reveal and scroll-only are admitted. Those
use the authentic projected display offset and ID295's header caret geometry,
which keeps the composition cursor visible without replacing the committed
state. Editing movement must first resolve pending preedit; the caller then
uses the returned committed byte offsets with ID288 operation 3, not an
independent text mutation. Non-admitted movement and malformed inputs return
-22 with output unchanged. No caller input writes occur.

This is geometry for the supported English/Bengali shaping repertoire and
ID295's wrapping policy, not a claim of full bidirectional shaping, font-GDEF
ligature caret lookup or desktop IME/compositor acceptance.

## Verification

`/usr/bin/python3 -B r30v/test_geometry.py` uses ICU character-boundary
iteration over UTF-16 translated to UTF-8 offsets, HarfBuzz-backed independent
projected rows and layout oracle, and separately computes the navigation/hit/
scroll decision. Deterministic seeded tests include empty and long text, LF
and trailing LF, English, Bengali, mixed text, interior cluster boundaries,
duplicate soft affinity, both selection directions, desired x, hit outside
viewport, pending reveal/scroll, and scroll and viewport effects. It also
checks malformed layouts, sizes, pointers/aliases, direct input immutability,
and exact guarded read-only source/output spans. Benchmark uses the actual
literal native operation and pinned ID135 callback.
