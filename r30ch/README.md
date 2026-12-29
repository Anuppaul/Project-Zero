# R30-C-H — Native Unicode line-break properties and word-aware wrapping

**Bounded offscreen word-layout lab subgate PASS.** Not full UAX #14,
general font shaping, bidi, live word-aware Xorg editing or production
acceptance. 63-entry catalog (20 frozen, 38 additional RX, five R assets);
previous 59 descriptors and payloads remain identical. Three new native
RX routines total 2,975 bytes, including embedded prior decoder/property
routine; one new read-only 28,472-byte Unicode property asset.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 154 | PZLB151 read-only property asset | 28,472 |
| 155 | line_property(asset,asset_bytes,scalar) -> i64 | 224 |
| 156 | line_opportunities(text,bytes,asset,asset_bytes,map,capacity) -> i64 | 1,508 |
| 157 | word_wrap(glyphs,count,text_bytes,descriptor,stops,capacity) -> i64 | 1,243 |

Catalog 840,652 bytes, SHA-256
`459cbb502a0437aa9ba6a749b40aac541c377a4c59b9ab378e1b3e225c446bb3`.
Frozen SDK catalog capacity is 64 entries and 1 MiB. There is one
remaining slot; future growth needs qualified capacity evolution or
explicitly versioned catalog partitioning, not silent alteration of the
frozen release.

## Unicode data and admission

Unicode 15.1.0 local distribution data, with pinned source SHA-256 in
`ucd_data.py`; normalized source records and all 10,274 official test
vectors included. [Unicode license](UNICODE-LICENSE.txt). 154 holds
magic PZLB151 NUL, 3,557 u32 start/value pairs, reserved zero. Full 48
raw Line_Break classes, ID mapping in `ucd_data.py`; bit 6 marks
unassigned Extended_Pictographic (Cn intersection). Upper-bound lookup
155 returns class | bit 6; surrogate/out-of-range or malformed header
refused. Trusted immutable asset required, including sorted range starts.

156 admits only raw classes AL, HL, NU, ID, CM, ZWJ, SP, ZW, WJ, GL, BK,
CR, LF, NL, RI, EB, EM. It implements the applicable ordered UAX #14 15.1
rules within that profile, including hard breaks/CRLF, spaces/ZW,
combining inheritance and ZWJ, WJ/GL, alpha/numeric adjacency,
regional indicator parity and emoji base/modifier. Other raw classes
return -95, rather than an incorrect generic fallback. No normalization
or dictionary segmentation, no locale/punctuation/hyphen/Indic-special
rule claim beyond the stated class profile.

Strict UTF-8, 0..1,024 bytes. Output length exactly text bytes+1:
0 forbidden/interior UTF-8 byte, 1 optional, 2 mandatory; end mandatory
even for empty input, start forbidden for nonempty input. Null output and
zero capacity queries size only after validation; invalid input, spans,
unsupported class, and insufficient capacity leave output unchanged.
Stable mapped spans and immutable data required; no arbitrary pointer
safety guarantee. Scratch not zeroized.

## Word-aware layout

157 accepts the same 24-byte shaped glyph record and 16-byte stop format
as 148; descriptor 16 B LE (u64 map pointer, u32 wrap width 0..960, u32
map bytes = text bytes+1). It validates dimensions, map range, terminal,
initial and mandatory flags, glyph boundaries and counts, overlap and
output capacity. Mandatory hard LF breaks require sentinel records;
other mandatory internal boundaries rejected. Soft break flags inside a
grapheme are ignored. Last fitting legal grapheme boundary on current
row preferred on overflow; if none, emergency whole-grapheme wrap.
Trailing spaces preserved, no hyphen insertion; same 960px hard row cap,
32 px/em rounded advances, duplicate soft-wrap caret affinity and
64px row pitch. Width zero disables soft wrapping. Size query supported;
atomic refusal. At most 1,024 text bytes, 3,072 glyphs, 2,048 actual
stops. Callers supply stable consistent glyph and map records; no
assertion that arbitrary synthetic records correspond to real text.

## Actual consuming executables

`fixtures/word-query` (404,440 B) uses the prior multiline-query wire
protocol with native 156/157 instead of cluster-only wrap. `fixtures/word-render`
(782,040 B) produces 768×448 raw RGBX using two panels showing the same
Bengali paragraph, cluster-only vs word-aware wrap. Both linked by the
unchanged native SDK, inspected by unchanged Core; no compiler, assembler,
Python or external font runtime. [Actual native render](preview.png).
Only the pinned Bengali shaping profile is rendered; raw line properties
and opportunity map coverage do not imply rendering 48 classes/scripts.

## Reproduce and evidence

`sh r30ch/verify.sh` replays full preceding chain and this checkpoint.
All 1,112,064 Unicode scalar property values and 2,048 surrogate refusals
verified; 1,192 of 10,274 official vectors are in profile and pass, all
9,082 others explicitly refused atomically. 4,000 seeded profile maps,
1,800 synthetic and 500 real shaped word layouts (109 differ from
cluster-only), 128 actual native queries, 344,064 exact rendered pixels,
24 prior exact executable rebuilds. [Test results](components.json).

Full text gate remains open: live integration of word-aware layout,
remaining UAX #14 classes, general OpenType and bidi, IME, Wayland and
broader interoperability. Full expanded SDK gates: 1/14, unchanged.
