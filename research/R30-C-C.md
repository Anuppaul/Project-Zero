# R30-C-C — Font-specific Bengali shaping

Bounded Linux x86-64 lab subgate PASS, not full text gate or production
acceptance. [ABI, source, fixtures and verification](../r30cc/README.md).
47-entry candidate, 42 previous entries unchanged. Three new literal RX
routines (6,529 bytes), two new R assets (640,265 bytes).
Font-derived GSUB/GPOS compiler qualified independently against HarfBuzz;
runtime applies bounded rules and rasterizes variable-width positioned
glyphs with per-glyph A8 masks. Native SDK/Core link/inspect unchanged.

13,030 qualified unit oracle comparisons, 1,372 unsupported unit refusals,
28 words, five runs, 300 raster cases, 39 CLI cases, five native scene
lines, 204,800 exact scene pixels, 16 exact earlier executable rebuilds.
[Native output](../r30cc/preview.png) · [Machine-readable evidence](../r30cc/components.json).

Full text and expanded SDK gates remain open: general shaping/Bidi, font
fallback/scaling, visual cluster layout and IME/desktop integration remain.
Next: native shaped visual cluster/caret layout and broaden shaping.
