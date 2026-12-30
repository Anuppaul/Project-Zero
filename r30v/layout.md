# ID295 native wrapping and composition geometry

A Linux x86-64 SysV reusable function, authored as literal machine bytes. The layout uses ID293's projected glyph view. No Pango, compiler, assembler, host layout API or runtime Python is used.

| Register | Input |
|---|---|
| RDI | ID293 view pointer |
| RSI | exact input extent in bytes |
| RDX | usable line width in pixels (2..1024) |
| RCX | reserved, zero |
| R8 | output pointer (null for extent query) |
| R9 | capacity in bytes (zero for extent query, at most 131136) |

RAX is exact output bytes required/written, -EINVAL for invalid input, or -ENOSPC for a group exceeding the width or insufficient output. All extents must be mapped and stable. The destination must not overlap the input. Output is staged privately and unchanged on refusal. Stack requirement: 131592 bytes plus normal call overhead.

The output is little-endian, each item exactly 32 bytes (eight u32 words):

Header:

1. displayed byte length
2. group count
3. line count (always at least one)
4. caret line index (zero based)
5. caret x, relative to line origin
6. anchor line index
7. anchor x, relative to line origin
8. zero

The header is followed by exactly line_count line records:

1. first group index
2. group count on line
3. first glyph row index
4. glyph row count on line
5. inclusive source byte start
6. exclusive source byte end (including LF on hard-break line)
7. width in pixels including two-pixel LF marker
8. break kind: 0 final, 1 soft wrap, 2 hard LF

Then exactly group_count group records:

1. first glyph row index into original ID293 rows
2. glyph row count
3. inclusive source byte start
4. exclusive source byte end
5. line index
6. inclusive pixel x0, relative to origin
7. exclusive pixel x1, relative to origin
8. flags (ID293 pending/selection bits 0/1, bit 2 LF)

An empty final line after a trailing LF, or an empty document, has group index and glyph row index at their respective total counts, group and row counts zero, its source start/end at the document end, width zero and final break kind.

## Layout policy

Consecutive glyph rows with identical source range define an indivisible shaping group. Groups must cover the full source extent contiguously. For each line the native code accumulates advances in ID290 font units and rounds the absolute pen to pixels as floor((pen * 32 + 500)/1000). LF is a sole one-byte group with zero glyph metrics, rendered as a two-pixel marker at the line's pen. The preferred wrap opportunity is after a one-row, one-byte space (glyph ID 3); the same internal policy treats one-row, one-byte glyph ID 0 as a tab-like break (actual ID293 still refuses tabs). The no-break space glyph is not a preferred break. An overflowing group selects the latest preferred break already admitted on the current line; otherwise it selects the boundary immediately before the overflowing group. An indivisible group too wide even on an empty line is rejected. Leading/trailing whitespace is retained rather than deleted. No synthetic LF is inserted into source or glyph rows.

This is word-aware wrapping for the supported English/Bengali ID293 repertoire, not general Unicode UAX #14 line-breaking. Contextual shaping remains the existing ID290 result, including any kerning across a soft wrap. A separate reshape at new line boundaries is not performed. Caret and anchor inside a shaping group are interpolated proportionally by display byte offset using integer pixel arithmetic. Soft boundaries have canonical continuation-line affinity; before LF the caret is at LF x0 and after LF it is on the next line. This geometry does not itself choose valid grapheme editing positions; callers must use the ID288/ID135 grapheme validation when applying hit/navigation operations. No GDEF ligature caret lookup is claimed. Viewport origins and right caret padding are caller policy.

Maximum bounds: 2048 display bytes, 6144 glyph rows, 2048 groups, 2049 lines, 131136 output bytes. The implementation checks ID293 header/reserved words, record extents, contiguous source ranges, glyph IDs, nonnegative bounded advances, LF semantics, selection/pending style, pointer wrap, aliasing, and output capacity. Ordinary glyph x/y offsets are not needed by this layout; the raster operation must validate them and actual bitmap overhang.

## Verification

Run `/usr/bin/python3 -B r30v/test_wrap.py`. The external oracle groups independently projected HarfBuzz rows and derives line positions, source ranges, wrapping and caret/anchor coordinates. The native ID293 projection is also compared to the independent projection reference. Tests cover English, Bengali, mixed scripts, selection, pending, LF, blank lines, narrow overflow, multiple widths, maximum 2048-byte source and 2049 lines, ABI misuse, null and overlap, exact output boundaries beside inaccessible pages and read-only input.

The extended profile accepts glyph IDs 0–955, including U+2022 at slot 955. Earlier content remains valid.
