# R30-C-P — Native Bengali–Latin fallback, canonical aliases and kerning

Bounded two-font LTR shaping/Xorg subgate. IDs 177–185 add two
read-only assets and seven direct machine-code components; 91 genuine
entries, prior 82 byte-identical. Primary Noto Sans Bengali glyphs
0..678 unchanged; pinned Noto Sans fallback glyphs 679..954, 276
scalars including all ASCII letters, 161 canonical two-scalar aliases,
879 base rules, 11,458 recipes. Native sparse lookup for all 3,392
nonzero GPOS pair adjustments, within prior 1 MiB native ELF cap.
Caret-safe Latin profile disables liga/clig, not kerning.

Independent HarfBuzz exact glyph/position/cluster comparisons:
76,176 ordered pairs, 9,614 cross-font contexts, 2,000 seeded
documents, 138 actual CLI cases. 16,796 old primary units and
536 old masks exact, 200 raster pixel oracles, 2,667 keyboard cases,
16,000 staged transactions, 37 exact prior executable rebuilds and
22 actual Xorg groups. Authenticated native mixed Bengali–Latin,
accent keys and clipboard verified. [ABI/evidence](../r30cp/README.md)
· [Results](../r30cp/components.json) · [Actual Xorg capture](../r30cp/preview.png).

Expanded SDK remains 1/14. Next R30-C-Q: Unicode bidi property/
paragraph-level algorithm qualification; full visual bidi editing,
general shaping, IME, Wayland and production acceptance remain open.
