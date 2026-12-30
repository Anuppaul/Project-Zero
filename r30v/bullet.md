# Native bullet extension (R30-V)

The published base ABI IDs 290–292 are immutable. Their new compatible family is:

* **298** direct x86-64 shape: ID290 ABI, staging/capacity/error semantics preserved. U+2022 is one glyph at private slot 955, pinned Noto Sans Regular original glyph ID 526, advance 376 design units; original UTF-8 source span is three bytes. No replacement glyph or host shaping.
* **299** immutable 32 px atlas: PZBMA032, 956 slots, 447,153 bytes. All 955 old descriptors retain their metrics and mask data, with only nonzero offsets shifted 16 bytes to account for the appended descriptor. Bullet descriptor is (447089, 8, 8, 2, -16, 64). External source packing uses the already-pinned font (89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d).
* **300** direct x86-64 raster: ID292 ABI with the exact new table/header/extent constants; rejects inconsistent sizes and indices.
* **295** prepublication layout revision extends upper bound to exclusive 956; all prior layout results unchanged.
* **297** prepublication viewport revision accepts either exact old (955, 447073) or new (956, 447153) profile, checks aliasing against the actual descriptor length, and uses the matching trusted raster callback supplied by the consumer.

The pinned GPOS PairPos lookups contain no bullet first glyph, explicit bullet second glyph, or nondefault bullet second class. HarfBuzz differential comparisons verify actual adjacent glyph behavior.

External tooling bullet.py packs data and literal opcode branch fixups without assembling or compiling native code; test_bullet.py uses external independent HarfBuzz, FreeType/Pillow and exact raster/viewport pixel oracles. The existing layout and render suites are repeated against the revised components, including transaction/guard-page checks and runtime timings.
