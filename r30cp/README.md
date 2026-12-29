# R30-C-P — Native Bengali–Latin fallback, canonical aliases and kerning

Bounded two-font LTR native shaping and authenticated Xorg subgate.
91 genuine catalog entries: 20 frozen, 61 additional RX, ten R assets.
All 82 earlier descriptors and payloads remain byte-identical.

| ID | Version-one component | Bytes |
|---|---|---:|
| 177 | PZBNG003 combined shape rules and sparse kern data, R-only | 387,272 |
| 178 | PZBMA032 combined glyph atlas, R-only | 427,212 |
| 179 | shape_unit (ABI as 171) | 1,326 |
| 180 | shape_run (ABI as 172) | 4,269 |
| 181 | document (ABI as 173) | 5,034 |
| 182 | raster_run (ABI as 174) | 1,657 |
| 183 | word_wrap (ABI as 157; expanded glyph namespace) | 1,243 |
| 184 | word_action (ABI as 175) | 17,575 |
| 185 | keysym_action (ABI as 176) | 7,332 |

Catalog 2,507,154 bytes, SHA-256
`14a3355e0391b26e2cf0ee056f770c272a6c792ef330eec923c6f4c567a5f33b`.
No compiler, assembler, Python, HarfBuzz or external font engine in
runtime. External Python packs font rules/glyph coverage masks, literal
code and verifies outputs; expanded native SDK links; unchanged Core
inspects actual ELF. Selector selected-byte/final-ELF 1 MiB bound
remains unchanged.

## Two-font policy and ABI

Primary pinned Noto Sans Bengali keeps its glyph IDs 0..678, existing
metrics and masks. A second pinned OFL Noto Sans Regular TTF
([font](source/NotoSans-Regular.ttf), [license](FONT-LICENSE.txt))
has SHA-256 `89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d`.
Both fonts have 1,000 units/em. Native rule lookup chooses the primary
font first; missing printable ASCII and selected Latin-1/Extended-A
letters and Latin-1 spacing P/N/S symbols map to 276 fallback glyphs
at IDs 679..954. All 52 ASCII letters and missing ASCII punctuation
are supported. The exact admitted scalar list and glyph mapping are in
[font.json](font.json). 161 two-scalar canonical NFD aliases for
supported precomposed Latin letters use tag 5 keys, retaining original
logical UTF-8 cluster extent. No universal normalization or arbitrary
combining-mark shaping is claimed. Primary keys/recipes remain intact;
879 total base rules, 11,458 recipes. 955 atlas slots with existing
536 used primary glyphs plus 276 fallback glyphs.

GPOS lookup 2 (XAdvance pair adjustment) of the pinned Latin font is
extracted offline directly from font tables. 3,392 signed nonzero
adjustments out of 76,176 ordered pairs, stored as sorted 32-bit records
with 24-bit index and signed 8-bit value; zero omitted. Native binary
search in private run scratch applies adjustment only between adjacent
fallback glyphs, not across primary glyphs or LF. The Latin editor
profile disables liga/clig to preserve individual caret clusters; kern
remains enabled. Native shaping covers the stated repertoire and
two-scalar canonical aliases; not arbitrary GSUB/GPOS interpretation.
Kerning is paragraph-shaped before wrap and is not re-shaped at an
emergency break within a Latin word. Word-initial prebase forms after
fallback clusters are native. Original 24-byte glyph and 16-byte stop
records, descriptor sizes, strict UTF-8 and bounded capacities remain
unchanged; enlarged trusted font assets and 955-glyph wrap/raster
validation. No arbitrary pointer safety guarantee. Native keysym
supports ASCII, Latin-1 and admitted UCS letter/mark keys, with existing
modifier and clipboard handling; legacy non-UCS extended keysyms and
live keymap changes not claimed.

`fallback-shape` (411,128 B) reads up to 1,024 UTF-8 bytes including
LF and writes exact native 24-byte glyph records. Exit 1 usage, 2
refusal, 3 I/O. `fallback-editor` (994,296 B) uses authorized FD3,
native shaping, word wrap, raster, keyboard and clipboard; fits the
existing 1 MiB native SDK/Core limit. Actual Xorg capture in preview.png.

## Evidence

Run `sh r30cp/verify.sh`: pinned sources, prior verifier chain, fresh
assets, binary rebuilds and byte-identical evidence. The font data source
is cmap/hmtx/GPOS, not HarfBuzz outputs. Independent mixed-font HarfBuzz
oracle separates primary/fallback runs; Latin liga/clig disabled with
kerning enabled. 276 fallback scalars, 161 canonical clusters, 874
unit initial/medial cases, all 76,176 ordered pairs exact (3,392
nonzero), 9,614 cross-font context cases, 2,000 seeded documents, ten
targeted/capacity documents, 138 actual linked shape CLI cases. Ten
negative document/CLI cases and two extent/capacity refusals, 16,796
prior primary unit cases unchanged; three wrap namespace tests, 536
prior masks exact, 200 native raster pixel oracle cases and 2,667
keysym cases. 16,000 staged edits (15,806 committed, 194 atomic
refusals), 18 specific, 15 descriptor, one bad line asset, one danda,
seven contextual admits, one dotted-circle admit/five other Indic
refusals; 37 prior executable rebuilds exact. 22 actual authenticated
Xorg interaction groups including Latin keyboard, accent keyboard,
mixed Bengali/Latin paste, exact copy, kerning and independent pixels.

[Component evidence](components.json) · [Transaction results](transactions.json)
· [GUI results](gui.json) · [Actual capture](preview.png).

Full expanded SDK remains 1/14 gates. This is bounded Latin/Bengali
LTR fallback, not general multi-font shaping, arbitrary scripts, bidi,
IME, Wayland, accessibility, physical owner or production acceptance.
Next R30-C-Q: Unicode bidirectional property/paragraph-level native
algorithm qualification (separate from complete visual bidi editing).
