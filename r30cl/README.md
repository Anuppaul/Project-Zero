# R30-C-L — contextual punctuation, numeric line breaking and Unicode properties

**Bounded native line-break and actual authenticated Xorg subgate PASS.**
70 genuine catalog entries: 20 frozen, 44 additional RX, six R assets.
All previous 66 descriptors and payloads remain byte-identical.
New literal x86-64 runtime, byte packing and independent external testing
only; no assembler/compiler or external Unicode/shaping library at runtime.

| ID | Version-one ABI | Bytes |
|---|---|---:|
| 161 | Read-only PZLX151 extended line property data | 29,656 |
| 162 | contextual_property(asset,bytes,scalar) -> i64 | 226 |
| 163 | contextual_line_opportunities(text,bytes,asset,asset_bytes,map,capacity) -> i64 | 4,056 |
| 164 | contextual_word_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 16,716 |

Catalog 922,340 bytes; SHA-256
`43d3dfe2be52075693a23d3a0f355c81accf8a5aee6e97f9f7df10fc2a0b0b7b`.
Expanded R30-C-I native selector required; frozen SDK refuses 70-entry
catalog. Native Core inspector unchanged.

## Property and map ABI

161 is a new versioned immutable asset (not a replacement for 154):
PZLX151 NUL, LE count 3,705, reserved zero, sorted u32 start/value pairs.
Low six bits retain raw Unicode 15.1 Line_Break class, bit 6 unassigned
extended pictographic, bit 7 East Asian Width F/W/H, bit 8 QU with Pi,
bit 9 QU with Pf, bit 10 SA with Mn/Mc. Other bits zero. These are
purpose-specific flags, not full EAW or general-category enumerations.
Data reconstructed from pinned Unicode 15.1 sources in
`ucd_data_ext.py` and prior property data. [Unicode license](../r30ch/UNICODE-LICENSE.txt).
162 returns the packed value for valid scalar or -22 on invalid scalar
or malformed admitted header. Immutable sorted records required.

163 has the same byte-map interface and bounds as 159, but requires the
new asset. 42 of 48 raw classes admitted: previous 34 plus CP, OP,
QU, IS, SY, PR, PO and SA. SA defaults to CM for Mn/Mc or AL otherwise,
not dictionary segmentation. SG surrogates are invalid UTF-8; AK, AP, AS,
VF, VI remain explicitly unsupported (-95).
First pass resolves raw/effective class records and combining inheritance,
with number-run context, trailing close, RI parity and last non-space
index. Second pass applies ordered rules with bounded look-ahead for
initial/final quotes, contextual numeric sequences (including optional
opening punctuation), East Asian-width-dependent OP/CP, numeric
prefix/suffix and Hangul, plus previous rules. Numeric rules use the
Unicode 15.1 official LineBreakTest **Example 7 tailoring**, not a claim
of untailored UAX #14 equivalence. All state lives in a fixed 0xb000-byte
scratch frame; no heap, no test-string lookup, bounded 1,024 UTF-8 bytes.
Map values 0 forbidden/interior, 1 optional, 2 mandatory. Null/zero output
queries size, invalid spans/lengths -22, insufficient capacity -28,
unsupported raw class -95; refusal leaves output unchanged.
Stable mapped memory and trusted immutable assets required.

164 uses 158/160's 2,080-byte state and nine-u64 descriptor (new line
asset pointer/length), atomically commits only after native grapheme
edit, shaping, 163 map and 157 word layout pass. Prior assets/ABI
remain available. Actual `context-map` (37,848 B) reads raw UTF-8 stdin,
writes exact byte map; 0 success, 1 usage, 2 invalid/unsupported, 3 I/O.
Actual `context-editor` (811,896 B) uses the authorized Xorg FD3/cookie
contract, new native transaction/map path, and prior viewport. Bengali
digits and danda work in the live pinned shaping profile. Other newly
admitted line classes do not imply glyph rendering; examples with
commas, quotes, parentheses and percent glyphs remain atomically refused
by the current shaping repertoire.

## Verification

`sh r30cl/verify.sh` verifies hashes, replays prior chain, deterministically
rebuilds all native fixtures, and repeats the external test suites.
All 1,112,064 valid scalar property values matched, 2,048 surrogate
refusals and two property-admission refusals. 8,368 applicable official
Unicode vectors pass (4,727 prior exact); 1,906 other vectors refused.
7,056 class pair/context, 11,163 distinct property-context, 6,000 mixed
random, 2,000 legacy random exact, 24 targeted contexts, six capacities,
20 negative map checks, 153 actual native CLI successes and seven
refusals. 16,000 staged transaction checks (15,658 commits/342 atomic
refusals), 18 specific cases, 15 descriptor refusals, one bad asset,
one danda admission and seven contextual shape cases (three admitted,
four refused); 29 exact earlier executable rebuilds. 20 actual
authenticated Xorg interaction groups, independent HarfBuzz pixel
oracle; Bengali digit/danda paste/wrap/copy, previous live editing and
lifecycle. [Component results](components.json) · [Transactions](transactions.json)
· [GUI results](gui.json) · [Actual Xorg capture](preview.png).

Expanded SDK full gates 1/14. Remaining Indic LB28a rules and surrogate
refusal, full/default and tailored line-break qualification, general
OpenType shaping/bidi, IME, Wayland, accessibility and physical/production
acceptance remain open.
