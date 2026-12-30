# ID 297 wrapped viewport renderer

Native x86-64 System V entry. The six argument ABI matches ID 294:

    RDI ID 293 projected view address     RSI exact view bytes
    RDX descriptor address                RCX exact descriptor bytes (120)
    R8 RGBX canvas address                R9 exact pixel count (width × height)
    RAX positive visible line count or negative errno

Descriptor (120 bytes, little endian):

| Offset | Type | Value |
|---:|---|---|
| 0 | u32 | canvas width, 1–1024 |
| 4 | u32 | canvas height, 1–256 |
| 8 | u32 | horizontal origin; width − 2×origin − 2 must be at least 2 |
| 12 | u32 | initial baseline, >=32, baseline+8 <=height |
| 16,20,24,28,32 | u32 | ink, background, selection, preedit underline, caret, RGB24 (0x00RRGGBB) |
| 36 | u32 | opacity, 0–256 |
| 40 | u32 | baseline pitch, 40–256 |
| 44 | u32 | reserved zero |
| 48 | u64 | trusted ID 292 callable entry |
| 56 | u64 | immutable ID 291 or ID 299 atlas address |
| 64 | u64 | atlas bytes, exactly 447073 (955 slots) or 447153 (956 slots) |
| 72 | u64 | reserved zero |
| 80 | u64 | ID 295 layout address |
| 88 | u64 | exact layout bytes, 32–131136 |
| 96 | u32 | first visible line index (less than layout line count) |
| 100 | u32 | reserved zero |
| 104 | u64 | trusted ID 295 layout callback |
| 112,116 | u32 | requested caret line and x, relative to horizontal origin |

ID 295 is called for the exact current display projection and usable width
(width−2×origin−2), and the entire recomputed layout is compared with the
supplied data before any paint operations. Stale or malformed layout bytes
are refused. The caret must match ID 295's canonical line/x or the preceding
soft line's end, only if the preceding line's source end equals the display
caret's byte offset and canonical x is zero. This permits the two physical
positions of an affinity-sensitive wrap boundary without altering state.

After validation, the first visible line uses the initial baseline. Subsequent
lines use baseline+pitch; full decoration bands [baseline−32, baseline+8) must
fit the viewport. Render as many full bands as fit. Offscreen lines are not
drawn; an offscreen caret is not painted. Each visible line processes the
layout groups' [x0,x1) selection fill or preedit underline, then blends glyph
coverage in original row order via ID 292. Hard LF markers may receive
decoration but are excluded from the glyph run. The caret is painted last as
a 2×40 pixel rectangle. Empty lines are legitimate. The canvas is always
completely filled with the specified background prior to decoration and ink.
If any visible glyph cannot fit ID 292's bounds, propagate refusal; there is
no silent clipping or partial canvas output.

All writable data are staged in a private stack frame (0x160008 bytes, plus
callback stack requirements). The supplied view, layout, descriptor and atlas
must be readable stable mapped objects; callback addresses must point to the
specified pinned SDK code. The writable canvas must not overlap these input
extents. Null pointers, wrapped pointer ranges, invalid scalar sizes, and
overlap with output are rejected. Inaccessible but numerically plausible
addresses and concurrent mutation are outside the ABI. No caller data is
written until every visible line has succeeded. ID 292 and ID 295 negative
results propagate; other malformed inputs yield -EINVAL and insufficient
visible run or paint capacity yields -ENOSPC. A successful empty document
still displays one empty line.

Python is solely the external literal byte placer/relocator and verification
harness. No compiler, assembler, or Git CLI is invoked.

Verification: run `/usr/bin/python3 -B r30v/test_viewport.py` with pinned
ID 295 at `r30v/295.bin`, and upstream ID 291/292/293 test assets.
The external oracle reads ID 295 layout independently of ID 297, computes all
selection/preedit/caret geometry and blends coverage bytes explicitly per
pixel. The separate ID 295 tests establish correctness of layout itself.
Mixed English/Bengali, line wrapping, alternate soft affinity, scrolling,
selection, preedit, multiline and empty cases are exercised. Refusal tests
cover mutated layout, wrong extents, invalid affinity, null pointers,
output alias and exact guard-page bounds with read-only inputs. Benchmark
is local ctypes dispatch, layout regeneration, raster and stage publication,
not display server/IME integration.
