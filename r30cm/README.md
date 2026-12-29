# R30-C-M — full Unicode 15.1 official line-break test-profile qualification

**Bounded full official-vector native line-break and authenticated Xorg
subgate PASS.** 72 genuine catalog entries: 20 frozen, 46 additional RX,
six read-only data assets. Previous 70 descriptors and payloads remain
byte-identical, including PZLX151 property asset (161) and lookup (162).

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 165 | full_profile_line_opportunities(text,bytes,asset,asset_bytes,map,capacity) -> i64 | 4,366 |
| 166 | full_profile_word_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 17,026 |

Catalog 943,844 bytes, SHA-256
`c3d5e2dee060cf3c7a74a1b995a4e1f5b6a791dccb06071c57201eae560a5fe0`.
Requires the separate R30-C-I expanded native selector; the frozen
selector rejects this genuine catalog, and unchanged Core inspects the
native outputs. No compiled replacement, assembler, external Unicode
engine, Python or external shaping library in the runtime.

## Native rules and admission

165 preserves 163's interface and immutable 29,656-byte PZLX151 data.
The existing two-pass bounded effective-record algorithm now admits AK,
AP, AS, VF and VI, adding all four LB28a contextual patterns in the
Unicode 15.1 test-profile rules. U+25CC dotted circle is classified by
its scalar during native decode; a private bit on the effective record
preserves dotted-circle identity through attached CM/ZWJ, without
changing the raw AL class or public property asset/ABI. Previous and
next effective record reads stay sentinel-bounded (including previous
previous context). All 47 raw line classes that can occur in valid
Unicode scalar input are admitted. SG is the 48th raw property class,
but surrogates cannot be valid UTF-8. All 2,048 surrogate encodings
return -84 (EILSEQ) atomically. Native property lookup independently
rejects surrogate scalar values with -22.

The fixed 0xb000-byte scratch frame, up-to-1,024-byte strict UTF-8
text, optional/mandatory map, inherited combining context, quote,
numeric, Hangul, RI and prior rules remain. Size query via null
output and zero capacity; malformed spans/asset -22, malformed
UTF-8 -84, insufficient capacity -28. Stable mapped memory and
trusted pinned sorted assets required; no arbitrary pointer safety.
The current numeric policy is the Unicode 15.1 official LineBreakTest
**Example 7 tailoring** (see normalized test sources and R30-C-L).
Passing all official vectors does not establish untailored default
numeric-rule equivalence or universal locale/dictionary behavior.

166 retains the prior 2,080-byte state and 72-byte descriptor (same
asset 161), using 165 after prior native edit and shaping, before
157 wrap and commit. All negative outcomes leave document and clipboard
unchanged. The line-map engine now supports Indic classes, but the
application's bounded Bengali shaping font repertoire remains in
force. Six explicit newly admitted Indic/dotted-circle line-map
examples are refused atomically by the current shaping stage.
Actual Xorg editor preserves Bengali digit/danda wrap and clipboard.
Actual `full-line-map` (37,848 bytes) consumes raw UTF-8 stdin and
emits the exact byte map; 0 success, 1 usage, 2 invalid input,
3 I/O. `full-line-editor` (811,896 bytes) uses authorized FD3 and
16-byte cookie as prior; linked by expanded SDK and inspected by Core.

## Evidence

`sh r30cm/verify.sh` replays previous chain, hashes, byte rebuilds and
new suites. All 10,274 official vectors pass in the native callable
routine **and independently in the linked standalone executable**;
zero excluded vectors. All 1,112,064 valid Unicode scalar values match
the previous property lookup and independently produce native
single-scalar maps. All 2,048 encoded surrogates refused atomically,
plus 2,048 scalar property refusals and two property-admission refusals.
8,836 raw-class pair/context, 13,467 distinct-property context,
1,770 exhaustive Indic/dotted context sequences, 24 targeted context,
6,000 mixed random, 2,000 legacy random exact, six capacity, seven
malformed/size, eight pointer/extent/capacity refusal cases. 153 further
actual CLI success cases and four CLI refusals. 8,368 prior official
vectors independently rebuild exact maps.

16,000 staged edit transactions (15,658 commits / 342 atomic refusals),
18 specific cases, 15 descriptor refusals, one bad asset header,
one danda admission, seven contextual shape cases (3 admitted /
4 refused), six Indic shape refusals and 31 exact earlier executable
rebuilds. 20 actual authenticated Xorg interaction groups with independent
HarfBuzz pixel oracle, including unsupported Indic paste atomic
refusal within existing negative paste group. [Component evidence](components.json)
· [Transaction evidence](transactions.json) · [GUI results](gui.json)
· [Actual screenshot](preview.png).

Full expanded SDK gates remain 1/14. Untailored default numeric policy,
general OpenType shaping/bidi, IME, Wayland, accessibility, physical
owner and production acceptance remain open.
