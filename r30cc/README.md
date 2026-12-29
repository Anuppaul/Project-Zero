# R30-C-C — Native Bengali font shaping and variable-width raster

**Bounded font-specific shaping and offscreen rendering lab subgate verified.**
The full R30-C text gate remains open. 47 candidate catalog entries:
20 frozen, 23 additional RX, 4 read-only assets. Previous 42 entries are
byte-identical. New code is directly authored x86-64 bytes (6,529 RX bytes,
including embedded prior routines). No runtime font library, compiler,
assembler, HarfBuzz, Python, or external language runtime.

| ID | Version-one component | Bytes |
|---|---|---:|
| 137 | PZBNG001 compiled Noto Sans Bengali rules, R-only | 348,008 |
| 138 | shape_unit(text,length,table,initial,out,capacity) | 1,222 |
| 139 | shape_run(text,length,descriptor,descriptor_size,out,capacity) | 3,650 |
| 140 | PZBMA032 glyph masks, R-only | 292,257 |
| 141 | raster_run(canvas,pixel_count,descriptor,descriptor_size,records,count) | 1,657 |

Catalog: 775,930 bytes, SHA-256
`3af570d927fbe978b687dc2c946ed20c06f85b8e283d4aeda6c6f74e7ca4f207`.

## Scope and ABI

Pinned OFL Noto Sans Bengali Regular TTF and license are included for offline
reproduction. FontTools extracts GSUB ligatures, contextual single/multiple
substitutions, vowel forms and GPOS pair/mark-to-base rules. HarfBuzz 10.2.0 is
an independent offline qualification oracle, not the rule-data source.
379 base rules, 317 distinct base glyphs, 10,780 qualified recipe keys.
Pillow 13.0.0 creates per-glyph cropped A8 masks at 32 px/em, with bearings:
473 used glyphs, 472 nonempty masks. No full words are cached as images or
shaped output. Native routines decode current UTF-8, select rules and position
individual glyphs.

138: fixed trusted table, initial flag 0/1, 1–32 input bytes, at most seven
scalars, capacity 0–3. Output records LE `<Iiii>` (glyph ID, advance, x/y
offset in font units). 139: 32-byte descriptor of shape pointer/length and
grapheme pointer/length (four u64); at most 1024 input bytes and 3072 output
records. Each LE `<IiiiII>` record adds logical UTF-8 cluster start/end byte
offsets. Both accept NULL output and zero capacity for a count query;
negative results include -22 invalid argument, -84 malformed UTF-8,
-95 unsupported profile and -28 capacity. Stable mapped input and immutable
trusted asset spans are required. 139 validates/produces into scratch
before copying output.

141: 48-byte LE descriptor `<6I3Q>` (width, height, x, baseline, RGBX color,
opacity 0–256, atlas pointer, byte length, reserved zero). Dimensions
1–1024; exact pixel count. Font-unit positioning rounded to nearest pixel
at 32 px/em; positive y offset is upward. RGBX A8 blend, variable advance,
per-glyph bearings, preflight canvas bounds; returns total advance in font
units or negative error. Unsupported out-of-canvas placements are refused,
not clipped. Valid stable mapped spans required.

The profile covers selected Bengali single-base and one-to-three-consonant
conjunct rules with a bounded suffix set, initial/medial variants, selected
digits and punctuation. It does not implement arbitrary OpenType lookup
interpretation, reph, arbitrary multi-glyph conjuncts/marks, cross-cluster
kerning, full bidi, arbitrary font/size, font fallback, IME, or shaped
interactive desktop integration. Unicode segmentation is inherited from
R30-C-B. Unsupported units are refused; whole-run equivalence is established
only for the tested examples, not every possible string in the profile.

## Native artifacts and verification

`fixtures/bengali-shape` (371,864 B): UTF-8 stdin up to 1024 bytes, raw
24-byte glyph records stdout. Exit 1 usage, 2 invalid/unsupported, 3 I/O.
`fixtures/bengali-render` (668,225 B): original 640 × 320 rounded/gradient
scene, raw 819,200 RGBX bytes on stdout. [Actual render](preview.png).
Both constructed by unchanged native SDK, inspected by unchanged native Core.
No Xorg/physical acceptance claim for this offscreen renderer.

Run `sh r30cc/verify.sh` in the repository on the qualified Linux x86-64
lab with prior verification dependencies, FontTools, HarfBuzz 10.2.0 and
Pillow 13.0.0. Exact prior verification chain, pinned source checks, offline
font/atlas regeneration, literal byte/catalog and linked executable
rebuilds, native ABI and independent reference checks. Exact measured counts
are in [components.json](components.json), [font-evidence.json](font-evidence.json)
and [atlas-evidence.json](atlas-evidence.json). 13,030 qualified native unit
comparisons, 1,372 refusals, 28 words and five runs match independent
HarfBuzz; 300 raster oracle cases, 39 CLI cases, five scene lines and
204,800 exact pixels; all 16 previous executable rebuilds unchanged.
