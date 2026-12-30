# ID 294 native composition renderer

A bounded Linux x86-64 System V function that consumes projected display views
from ID 293, reuses the ID 291 coverage atlas and ID 292 raster callback, and
writes a complete top-down RGBX viewport. The runtime instructions are directly
authored machine bytes. Python is only the external byte-layout/relocation
utility and independent verification harness.

```
RDI view pointer          RSI exact view byte count
RDX render descriptor     RCX descriptor bytes (80)
R8  canvas pointer        R9 exact canvas pixel count (width * height)
RAX positive rendered line count (empty document counts as one)
    or negative errno; no canvas writes on failure
```

Descriptor, little-endian:

| Offset | Type | Meaning |
|---:|---|---|
| 0 | u32 | viewport width, 1–1024 pixels |
| 4 | u32 | viewport height, 1–256 pixels |
| 8 | u32 | horizontal origin; origin + 2 must fit width |
| 12 | u32 | initial baseline; baseline >= 32 and baseline + 8 <= height |
| 16 | u32 | ink, 0x00RRGGBB |
| 20 | u32 | background, 0x00RRGGBB |
| 24 | u32 | selection fill, 0x00RRGGBB |
| 28 | u32 | pending/preedit underline, 0x00RRGGBB |
| 32 | u32 | caret fill, 0x00RRGGBB |
| 36 | u32 | ink opacity, 0–256 |
| 40 | u32 | line height, 40–256 pixels |
| 44 | u32 | reserved zero |
| 48 | u64 | ID 292 callable entry |
| 56 | u64 | ID 291 atlas address |
| 64 | u64 | ID 291 length, exactly 447073 bytes |
| 72 | u64 | reserved zero |

The callback and immutable atlas must match their trusted SDK catalog payloads.
Callers provide stable mapped readable view/descriptor/atlas extents and a
separate stable writable canvas. Input concurrency/mutation is outside the
contract. A private 0x120008-byte (1,179,656-byte) stack frame plus ordinary
callee/ID 292 requirements is needed. Pointer nulls, wraparound, exact sizes,
and output overlap with view, descriptor or atlas are validated. The function
cannot authenticate arbitrary inaccessible addresses or replacement callbacks.

The view uses ID 293's 32-byte header and 32-byte records exactly. Up to 6144
rows and 2048 display UTF-8 bytes, at most 3072 glyph rows per line, are
admitted subject to viewport bounds. Each line preserves glyph row order and
uses a compact 24-byte ID 292 run with original display source byte spans.
A newline row (glyph 0xffffffff) is a one-byte range with zero advances and
offsets; it advances the baseline by line height and resets the pen to origin.
Empty lines, repeated LF, and trailing LF are supported. A document cannot
wrap automatically, scroll, or clip; overflow refuses the entire viewport
rather than silently discarding text. The caller retains its source and may
select a suitably bounded independent view. The 1024-pixel width bound comes
from ID 292's existing maximum.

## Pixel contract

The canvas is filled with the specified background. Consecutive glyphs with
identical source ranges form a shaping group; group ranges cover the source
contiguously and flags agree within each group. The renderer validates display
positions, preedit range, selection flags, reserved fields, glyph ID, advance
bounds and LF semantics. It delegates mask, offset and glyph bounds checks to
ID 292. A renderer group begins at

```
x0 = origin + floor((pen_units*32 + 500)/1000)
x1 = origin + floor(((pen_units + sum(group_advances))*32 + 500)/1000)
```

The LF marker uses x1=x0+2. A selected group is filled over [x0,x1) ×
[baseline−32,baseline+8), and pending preedit underlined over [x0,x1) ×
[baseline+4,baseline+6). Zero-width groups have no decorated pixels.
The line's ID 292 call blends glyph masks after decorations; opacity affects
only text ink. The two-pixel-wide caret is painted last (over ink). For a
display caret C inside group byte span [lo,hi), its x is
x0+floor((x1−x0)*(C−lo)/(hi−lo)). For a range boundary the next group position
is used, while a final document-end caret uses the final pen. In particular,
a caret before LF is at the LF marker and a caret after LF is on the next
line. The byte interpolation is a deterministic approximation for a caret
inside a shaping group covering multiple graphemes. It does not claim
OpenType ligature-caret/GDEF placement.

Rendering is performed in private scratch, then the entire viewport is
copied into the caller's canvas only if every line and decoration fits.
Invalid input yields -EINVAL, insufficient viewport/run capacity yields
-ENOSPC, and errors from ID 292 propagate. No clipping, no partial canvas,
no changes to the view or descriptor. The caller must handle viewport refusal
and not replace its current view with stale or invalid data.

## Verification

Run `/usr/bin/python3 -B r30u/test_render.py` (relative directory
may be renamed to its release directory). The external test uses the pinned
R30-S atlas/shape/raster and R30-T ID 293 bytes; independent HarfBuzz view
oracle, explicit coverage-mask blending, selection and underline geometry,
and caret placement compare all rendered pixels. The suite exercises mixed
English/Bengali, grapheme-internal shaping-group caret approximation, both
selection directions, pending text, newline behavior, largest viewport,
opacity, malformed input, overlap, transactional overflow, and exact output
boundaries adjacent to inaccessible pages with a read-only input.

The renderer is a native reusable component, not a live display server,
desktop IME, XWayland, or a full Unicode paragraph renderer.
