# R30-C-D — Native visual cluster, caret and selection geometry

**Bounded left-to-right shaped single-line geometry lab subgate verified.**
Full R30-C remains open. 50 candidate catalog entries: 20 frozen, 26
additional RX, four R data assets. All previous 47 descriptors and payloads
are byte-identical. New direct literal machine code: 1,128 RX bytes.
No compiler, assembler, font library, Python, or external runtime required.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 142 | visual_boundaries(glyphs,count,text_bytes,out,capacity) -> i64 | 543 |
| 143 | visual_hit(boundaries,count,x) -> i64 | 267 |
| 144 | visual_selection(boundaries,count,anchor,active) -> i64 | 318 |

Catalog 777,226 B, SHA-256
`6b5810964285528317d30ad895824fcaa4009f805cd62ce026bba107b2f7eae0`.

## ABI and limits

142 consumes R30-C-C 24-byte LE glyph records (gid, signed font-unit
advance/x/y offset, logical UTF-8 byte start/end). Up to 3,072 glyphs,
1,024 text bytes, 1–3 glyphs per cluster, gid <679, 0–4,096 advances,
offsets within ±4,096. Cluster ranges must form a contiguous nonempty
partition of the supplied byte count, with consecutive records sharing the
same range. Empty text has one boundary. Geometry uses total cluster
advance, not ink bounds; 32 px/em and 1,000 units/em, cumulative rounding
`(pen * 32 + 500) / 1000` using integer division (never per-glyph rounding).
Output LE pairs `<II>`: (UTF-8 byte offset, horizontal pixel position).
Always starts (0,0); up to 1,025 boundaries. NULL out/zero capacity count
query; otherwise nonnull disjoint output. Validate and produce into private
scratch before copying. -22 invalid metadata/overlap, -28 too little capacity.
This ABI validates metadata, not raw UTF-8; use 139 to obtain text-derived
records. Stable mapped spans required; raw arbitrary pointers are not safe.

143 and 144 validate the full table: first (0,0), offsets strictly increasing
and ≤1,024, pixel positions nondecreasing and ≤402,653. 143 takes signed i64
x relative to line origin, returns nearest boundary byte offset, breaking
ties toward later offsets; negative x clamps to first and x at/beyond the
last position clamps to last. Zero-width clusters remain keyboard-addressable.
144 takes two unsigned u64 byte offsets, returns packed u64 low 32 bits
left pixel, high 32 bits right pixel; equal endpoints give caret x in both
halves. Either logical endpoint may be active, range is normalized geometry.
-22 invalid table, -34 offset absent. These routines are read-only over
stable spans and produce no result for invalid input.

## Executables

`fixtures/bengali-visual` (371,864 B): stdin 16-byte LE header (two signed
i64 x coordinates) plus 0–1,024 UTF-8 bytes, exact EOF. Output LE four u32
(anchor byte offset, active byte offset, left x, right x) followed by every
eight-byte boundary record. Exit 1 usage, 2 invalid/unsupported, 3 I/O.
Actual native shape → layout → two hit tests → selection; the input points
are not precomputed. `fixtures/selection-render` (668,225 B) produces an
original 640 × 320 RGBX frame (819,200 B), with live native geometry for
forward selection, reverse selection and collapsed caret. [Actual native
render](preview.png). Both linked by unchanged native SDK, inspected by
unchanged native Core. Offscreen rendering, not interactive Xorg acceptance.

## Verification

Run `sh r30cd/verify.sh` on the qualified Linux x86-64 lab with prior
verification dependencies. Exact previous chain, literal byte rebuild,
catalog and ELF reproducibility, independent Unicode 15.1 reference and
HarfBuzz glyph comparison, 1,200 seeded synthetic layout cases,
20,400 hit tests, 15,575 selection tests, edge/refusal tests, 143 actual CLI
cases, five independently checked scene lines, 204,800 matched pixels,
18 byte-identical previous executable rebuilds. Counts in components.json.

No full complex-text claim: the prior qualified Bengali profile only,
single-line LTR, fixed 32 px/em, logical grapheme stops (no ligature-internal
caret), no bidi, line wrapping, proportional multi-font layout, arbitrary
OpenType, general hit testing, accessibility or IME. Actual shaped desktop
editing/mouse integration and broader shaping remain open.
