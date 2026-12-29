# R30-C-F — Native multiline document layout and viewport

Bounded Linux x86-64 lab subgate verified; full text gate remains open.
57 entries: 20 frozen, 33 additional RX, four R assets. All prior 52
entries remain byte-identical. New RX code: 7,181 bytes including embedded
prior native shape routine. No compiler/assembler or Python runtime.

| ID | SysV ABI (returns signed i64) | Bytes |
|---|---|---:|
| 147 | document(text,bytes,descriptor,descriptor_bytes,glyphs,capacity) | 4415 |
| 148 | wrap(glyphs,count,text_bytes,wrap_px,stops,capacity) | 915 |
| 149 | hit(stops,count,scroll_x,scroll_y,view_x,view_y) | 618 |
| 150 | reveal(stops,count,index,scroll_x,scroll_y,packed_viewport) | 647 |
| 151 | blit(dst,dst_pixels,src,src_pixels,descriptor,descriptor_bytes) | 586 |

147 uses the existing 32-byte shape descriptor (two pointer/length pairs)
and pinned Bengali font/grapheme assets. Up to 1,024 UTF-8 bytes. LF is a
hard paragraph separator, including empty paragraphs. Each LF produces a
24-byte glyph sentinel (gid=0xffffffff, advance/dx/dy=0, byte start/end
exactly one apart); other records retain 139's format and absolute byte
ranges. Output sizing (null output, zero capacity) and atomic refusals.

148 accepts at most 3,072 records. Greedy soft wrap before a whole shaped
grapheme at 32 px/em, cumulative rounded advances per row. Width 0 disables
soft wrap; 1..960 sets target. A single oversized cluster is allowed within
the hard 960px row cap. 16-byte LE stop records: byte offset, visual row,
pixel x, glyph index (four u32). Soft wrap duplicates the shared byte/glyph
boundary on distinct rows; hard LF consumes one glyph/byte. Empty document
has one stop. Up to 2,048 actual stops; size query supported. Capacity and
invalid-input errors do not modify output.

149 returns nearest stop index, clamping y to extant rows (64px pitch),
later stop on ties except negative x selects row start. View coordinates
signed ±65,536; scroll x 0..960, y 0..65,600. 150 returns packed u32
scroll x/y ensuring selected caret pixel and entire 64px row visible,
clamped to document extent. Viewport width 1..1,024, height 64..1,024
packed width | height<<32. Stop tables are validated before use.

151 descriptor 40 bytes, LE: 4 u32 dimensions dst W/H and src W/H,
2 i32 placement x/y, 4 u32 half-open clip x0/y0/x1/y1. Dimensions
1..1,024, exact pixel counts, disjoint source and destination. Descriptor
snapshotted before writes; return copied pixel count. Invalid input leaves
destination unchanged. Stable mapped spans and trusted immutable assets
required; no arbitrary-pointer safety guarantee.

## Actual executables

`fixtures/multiline-query` (371,864 bytes): stdin 32-byte LE header
(wrap width, viewport W/H, scroll x/y, signed pointer x/y, reserved zero)
then UTF-8 text up to 1,024 bytes, exact EOF. Stdout four u32 (hit index,
revealed scroll x/y, stop count) then 16-byte stop records. Exit 1 usage,
2 refusal, 3 I/O. `fixtures/multiline-render` (753,553 bytes) writes
768×448 RGBX pixels (LE u32 0x00RRGGBB) to stdout, using actual native
shaping, wrapping, caret reveal, row raster and clipped blit. Left panel
vertical scroll 212px; right panel horizontal scroll 287px. Native internal
caret hit roundtrip checked. [Actual rendered preview](preview.png).

## Reproduce

From repository root, `sh r30cf/verify.sh`. External Python only for
literal byte layout, independent testing, hash checking and preview
conversion; native SDK links both executables and Core inspects them.
See [test results](components.json). 9 independent HarfBuzz document
comparisons, 400 randomized paragraph cases, 854 document layouts, 1,400
synthetic wraps, 22,400 hits and 22,400 reveal oracles, 1,800 clipped blits,
128 exact CLI cases, 14 CLI refusals, 344,064 exact pixels, 21 prior
executable rebuilds. Previous regression chain retained.

Scope: LTR pinned Bengali profile, greedy cluster wrapping (not UAX #14
word breaks), bounded viewport. Offscreen rendered demo, not a live
multiline editor; actual interactive multiline Xorg, generalized font
shaping, bidi, IME, Wayland and full text acceptance remain open.
