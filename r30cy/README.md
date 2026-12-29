# R30-C-Y — Native Arabic joining, contextual glyphs and mark-base anchors

Linux x86-64 SysV, Unicode 15.1, pinned Noto Naskh Arabic Regular
(1,602 glyphs, 1,122 cmap scalars, 1,000 units/em). Five new literal
RX components, 114 genuine entries (20 frozen + 83 additional RX +
11 R). Previous 109 byte-preserved. No compiler, assembler, Python,
HarfBuzz or font-library dependency in native runtime. External
fontTools packs immutable tables; external HarfBuzz is test-only.

| ID | ABI |
|---|---|
| 204 | `joining_type(scalar_u64) -> int64` |
| 205 | `font_glyph(scalar_u64, form_u64) -> int64` |
| 206 | `shape_runs(scalars_u32le, count, ends_u32le, run_count, output, capacity) -> int64` |
| 207 | `mark_base_anchor(base_gid_u64, mark_gid_u64) -> int64` |
| 208 | `text_shape(utf8, bytes, output, capacity) -> int64` |

204 returns Unicode Joining_Type U=0, R=1, L=2, D=3, C=4, T=5.
Non-scalars refused. Complete Unicode 15.1 property range table,
not limited to Arabic. 205 returns glyph ID low u16 and nominal
advance high u16 (font design units) in a nonnegative u64. Forms
0 isolated/default, 1 final, 2 initial, 3 medial. Arabic default
font's GSUB single-substitution fina/init/medi lookups 11/12/13
are extracted exactly. If no substitution applies, use cmap
glyph. Missing cmap returns -2, invalid scalar/form -22.
Neither shaping arbitrary OpenType features nor a guarantee of
full glyph coverage; font glyph ID namespace is font-specific.

206 is one or more explicit logical shaping runs (exclusive u32
endpoints strictly increasing, final = count; empty requires zero
runs). Caller supplies boundaries, e.g. resolved direction/line
runs, before reordering. This does not itself derive boundaries
from the previous bidi map, or claim integrated paragraph shaping.
Within each run, skip T and connect previous L/D/C to current
R/D/C; U breaks joining. ZWJ participates as C, ZWNJ breaks as U.
Connection bit 0 joins preceding logical scalar; bit 1 joins
following logical scalar. R/L/D select the form from mask; C,
U and T use default glyph. Script-specific special Syriac forms,
font ligatures, contextual alternatives and ccmp are outside this
single-substitution API. Caller can apply 207 to explicit base/mark
glyphs. 208 validates strict UTF-8 and shapes one logical run.
Count/capacity bounded to 1,024 scalars; bytes <= 1,024 in 208.
Capacity in records; null output/zero capacity validates and
returns scalar count. Stable readable inputs and valid writable
output required; pointer arithmetic checked. Output staged and
alias-safe; -22 invalid, -28 insufficient capacity, UTF-8 decoder
errors propagated. No arbitrary pointer probing.

16-byte record per logical scalar, little-endian:

| Offset | Field |
|---|---|
| 0 | u32 original scalar |
| 4 | u16 font glyph ID (65535 unavailable/hidden) |
| 6 | u16 nominal advance (0 unavailable/hidden) |
| 8 | u16 run ordinal |
| 10 | u8 joining type |
| 11 | u8 connection mask |
| 12 | u8 contextual form index |
| 13 | u8 flags: 1 missing glyph; 2 hidden ZWJ/ZWNJ; otherwise 0 |
| 14 | u16 reserved zero |

207 extracts the font's GPOS lookup 0, type 4, one subtable,
five classes. Returns signed i16 dx,dy packed in low 32 bits
(dx first), zero extended; relative to base glyph origin in
font units. Exact base anchor minus mark anchor. Missing class/
base/mark anchor returns -2; out-of-range glyph IDs return -22.
Does not apply mark-to-mark, ligature attachment, bidi ordering,
rasterization or pixel scaling. It is an anchor query, not a
complete mark attachment engine.

Source: Unicode 15.1 ArabicShaping.txt and DerivedJoiningType.txt
complete compressed files, license included. Original SHA256:
c289c5fbc632fe3d5f969b5592d5f7fbdbc4b01f0f1370a38b83df5f6b94310c
and 2e0ed3733272299007cf0b76e84a8a653192d99a4429d2232fffcabccfd2d462.
Independent oracle derives default T from prior UnicodeData
Mn/Me/Cf then overrides explicit ArabicShaping entries. Font
source SHA256 8c67eaa2f0086872628fc3f7f760386f83c8be5c5e9a1ba3a38891237b2ac7cb
(OFL, bundled license). GSUB/GPOS design tables used with native
lookup; no captured HarfBuzz runtime substitutions.

CLI reads raw UTF-8, returns logical records; exit 1 usage,
2 refusal, 3 I/O. Native SDK links and Core inspects executable.

```sh
printf 'بَب' | ./r30cy/fixtures/arabic-shape | od -An -tx1
sh r30cy/verify.sh
```

All valid scalar joining classes, all cmap/form choices, all
glyph-pair anchor choices and exact external HarfBuzz comparisons
on bounded simple Arabic text verified. Actual glyph positioning
reference uses 20 single-base/mark cases. No full Arabic shaping
conformance, ligatures, mark stacking or rendered pixels claim.
Next: native bidi-to-glyph run orchestration, required ligatures,
mark attachment/stacking and geometry. Full P1, RTL editing,
IME, Wayland, accessibility, production and physical acceptance
remain open. Expanded SDK full gates 1/14.
