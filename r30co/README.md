# R30-C-O — Native mixed Bengali punctuation, numbers and symbols

Bounded native shaping and authenticated Xorg lab subgate. 82 genuine
catalog entries: 20 frozen, 54 additional RX, eight R-only assets.
All earlier 74 descriptors and payloads remain byte-identical.

| ID | Version-one component | Bytes |
|---|---|---:|
| 169 | PZBNG002 shape rules, read-only | 352,544 |
| 170 | PZBMA032 expanded glyph mask atlas, read-only | 305,689 |
| 171 | shape_unit (same ABI as 138) | 1,252 |
| 172 | shape_run (same ABI as 139) | 4,003 |
| 173 | mixed_document (same ABI as 147) | 4,768 |
| 174 | raster_run (same ABI as 141) | 1,657 |
| 175 | mixed_word_action (same ABI as 168) | 17,309 |
| 176 | keysym_action (same ABI as 153) | 852 |

Catalog 1,653,730 bytes, SHA-256
`55d161df06920f1e1bececc376d93b60eb6b75859ea15df9d1092803f1ccb41c`.
All executable runtime code directly authored machine bytes; no compiler,
assembler, Python, HarfBuzz, or external font engine in runtime. The
expanded native SDK links actual ELFs; frozen Core inspects them.

## Repertoire and ABI

Use the prior pinned OFL Noto Sans Bengali Regular font, license and
original immutable Bengali recipe table. External layout tooling reads
cmap/hmtx and derives new per-glyph singleton rules, qualifying each
against independent HarfBuzz. No string/image or HarfBuzz output cache.
All 63 previously absent spacing punctuation, numbers and symbol
scalars from this font's cmap (Unicode categories P/N/S/Z) now have
a plain singleton rule. This includes ASCII digits and punctuation
present in the font, Bengali currency/fraction symbols, NBSP, Unicode
quotes, dashes, rupee and dotted circle. Full list in [font.json](font.json).
442 base rules and 10,906 recipes; 536 used glyphs, 534 nonempty masks.
All earlier 473 used glyph masks/metrics remain pixel-identical.

New singleton key space uses tag 4 plus full scalar outside the Bengali
block, preserving original base keys and recipes. Singleton path rejects
additional unqualified marks. The initial/medial state is corrected
after admitted singleton punctuation, symbols and digits: for example,
prebase forms after a Bengali digit differ from after a Bengali letter.
The prior 14,402 native unit cases remain byte-identical (including
refusals); previous standalone and GUI components remain unchanged.
Actual mixed document uses the existing strict Unicode segmentation,
LF paragraph sentinel, 24-byte glyph records with logical UTF-8
cluster extents and native default-policy line wrap (167/157).
ABI limits/error/atomic semantics remain the same with new shape
asset and atlas byte lengths. Trusted pinned stable assets required.
New keysym component delegates previous key handling and adds supported
non-Bengali UCS/Latin-1 singleton symbols; modifier restrictions remain.
Window keymap is captured at startup; live remapping is not supported.

`mixed-shape` (376,392 B) reads up to 1,024 raw UTF-8 bytes including LF,
writes exact native 24-byte glyph records (exit 1 usage, 2 refusal,
3 I/O). `mixed-editor` (833,944 B) is the authenticated native FD3 Xorg
editor using expanded shaping, default wrapping, raster and keyboard.
Actual Xorg capture shows mixed Bengali punctuation/currency/numbers.

## Evidence

Run `sh r30co/verify.sh` for pinned sources, prior full chain, fresh
asset extraction, byte-identical binary and evidence replay.
63 scalar admissions, 126 initial/medial unit cases, 3,969 exhaustive
symbol pairs, 3,276 mixed word/symbol contexts, 50 Bengali digit/prebase
contexts, 2,000 mixed documents, eight targeted/capacity documents with
independent HarfBuzz glyph IDs, positions and complete UTF-8 cluster
ranges. 136 actual linked CLI matches, ten negative CLI and atomic
document cases, two extent/capacity refusals. 14,402 exact prior unit
cases, 473 exact prior masks, 200 exact independent raster-image pixel
comparisons, 464 key tests. 16,000 staged edits (15,736 committed,
264 atomic refusals); 18 specific, 15 descriptor, one bad line asset,
one danda case. All seven selected contextual shapes admitted; one of
six Indic/dotted samples admitted, five fail atomically. 35 exact prior
executable rebuilds. 21 actual Xorg groups with independent HarfBuzz
pixel oracle, mixed paste, ASCII and UCS rupee keyboard and exact copy.

[Component results](components.json) · [Transactions](transactions.json)
· [GUI](gui.json) · [Screenshot](preview.png).

This is not arbitrary OpenType shaping or full mixed-script font
fallback. Latin letters are absent in this font; unsupported scripts,
missing glyphs, soft hyphen/control rendering, dotted-circle-plus-mark
and broader Indic/reph remain unqualified or refused. Bidi, IME,
Wayland, accessibility, physical owner and production acceptance open.
Full expanded SDK remains 1/14. Next R30-C-P: bounded Latin font fallback
and script/run selection with glyph ID namespaces and independent
mixed-script shaping/cluster qualification.
