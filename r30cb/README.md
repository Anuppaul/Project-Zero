# R30-C-B — Unicode 15.1 grapheme segmentation and native editing

**Unicode 15.1 default extended grapheme boundary and native Xorg editing
subgate verified. Full R30-C remains open.** 42 catalog entries: 20 unchanged
frozen entries, 20 additional RX entries, two read-only data assets.
All previous 38 descriptors and payloads remain byte-identical.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 133 | PZGRP151 trusted immutable Unicode property data (R-only) | 15,656 |
| 134 | grapheme_property(table, byte_length, scalar) -> i64 | 224 |
| 135 | grapheme_boundaries(text, byte_length, table, table_length, records, capacity) -> i64 | 1,540 |
| 136 | grapheme_action(state, state_size, action, shift, descriptor, descriptor_size) -> i64 | 6,266 |

8,030 added RX bytes (including embedded earlier native routines).
Code authored directly as x86-64 instruction bytes. Offline Python normalizes
Unicode data, lays out records/fixups and verifies results; no runtime Python,
Unicode library, assembler, compiler, Xlib or font library.
Catalog SHA-256:
`551510ef6f9164f47abba6f5fdfb7abc467691b64fd5e13144a1a295a7a45009`.

## Data and segmentation contracts

133 is a read-only **Unicode 15.1.0** table, 16-byte header (8-byte PZGRP151
magic, little-endian u32 range count = 1,955 and reserved zero) followed by
sorted (u32 inclusive range start, u32 flags) pairs. First start zero; a
range ends before the next start, last ends at U+10FFFF. Flag bits 0..3:
Other, CR, LF, Control, Extend, ZWJ, Regional_Indicator, Prepend, SpacingMark,
L, V, T, LV, LVT respectively (0..13); bit 4 Extended_Pictographic;
bits 5..6 Indic_Conjunct_Break (0 none, 1 Consonant, 2 Extend, 3 Linker).
Asset SHA-256:
`85969457f32484da81ba8f9d4f9dec829f992045b26cef1c3476775080248249`.

The source property records and all 1,187 official default break vectors
are included as normalized files under ucd/. They were derived from pinned
Unicode 15.1 source files installed locally; original source hashes in
ucd_data.py. They are modified data and test vectors, not new Unicode standard
editions; [Unicode license](UNICODE-LICENSE.txt). The optional extraction
command is `python3 -B r30cb/ucd_data.py extract /usr/share/unicode DEST`,
requiring the exact pinned sources; normal verification regenerates the data
from the bundled normalized files and needs no external download.

134 binary-searches the greatest start <= scalar, returns packed property
flags or -22 for invalid arguments/header/scalar. Trusted immutable exact
table length, sorted keys and flags are caller invariants; no general
untrusted-table certification. Valid Unicode scalars only; surrogates refused.

135 implements default Unicode 15.1 extended grapheme boundaries
(GB1/GB2, CR/LF/control, Hangul, Extend/ZWJ, spacing marks, prepend,
Indic conjunct GB9c, emoji GB11 and regional indicator GB12/13, otherwise
break). Explicit bounded state tracks RI parity, EP/Extend/ZWJ sequence and
Indic consonant/linker chain. Input is strict UTF-8, 0..65,536 bytes.
Outputs pairs of little-endian u32 byte offset and scalar index, including
start and end (empty text has a single (0,0) record). Null output and
capacity zero computes count only. Otherwise capacity is in records,
1..65,537, output span must be disjoint from input and table. Returns
record count or negative errno (-22 invalid descriptor, -84 malformed
UTF-8, -28 inadequate capacity). First scan validates/counts before any
output write; second scan writes. Caller provides stable mapped spans,
immutable pinned table, and exclusive output; not arbitrary pointer safety.

## Editing ABI

136 preserves [R30-C-A state layout](../r30ca/README.md) and action numbers,
including scalar cursor/anchor indices for backwards interoperability.
It requires cursor and anchor already be at grapheme boundaries (-34 for
interior/out-of-range). Descriptor is exactly 32 bytes: u64 table pointer,
table bytes, insertion pointer, insertion bytes. Table and nonempty insert
must not overlap state; table is the pinned read-only data. Non-insert
actions require null insert pointer/zero size. Shift allowed for moves only.
Left/right navigate whole clusters, Shift extends by whole clusters,
backspace/delete expand empty selection to surrounding whole cluster;
copy/cut preserve exact selected bytes. After mutation, re-segment and snap
cursor/anchor forward if the insertion or deletion creates a joined cluster.
On refusal the original state remains unchanged: all actions apply to a
private 2,080-byte working copy and commit only after successful validation.
State and stack scratch are not zeroized; mapped-span contract only.

## Actual SDK-linked native applications

- `fixtures/grapheme-offsets`: 19,752 bytes, exact EOF strict UTF-8 stdin
  (<=65,536 bytes), stdout boundary pairs, count implicit in output size.
  Exit 1 usage, 2 invalid input, 3 I/O. SHA-256
  `6c807354b1cdb501497d37d5922d9289bfac9c382d45af244d9eb0af81e8f01b`.
- `fixtures/grapheme-editor`: 117,368 bytes, authenticated X11 FD3/cookie
  contract unchanged, links new grapheme state component and both R-only
  assets (77,128-byte frozen font plus 15,656-byte segmentation asset).
  Actual Xorg GUI uses grapheme-aware navigation, selection, deletion and
  ordinary bounded clipboard transfers. Existing fixed-cell scalar glyph
  renderer displays unsupported scalars with replacement glyphs: Bengali
  **navigation and UTF-8 data editing**, not Bengali typographic shaping.
  SHA-256 `14c7c83b4ee6d3a7231f93474c0cc5b421e6bfd08ef2bafc4bec6b86fe983b39`.
  [Actual Xorg screenshot](preview.png).

Both apps linked using frozen native SDK, inspected by frozen native Core;
separate RX and R-only LOAD segments, nonexecutable GNU stack. The historical
scalar editor is unchanged.

## Evidence, scope and next work

`sh r30cb/verify.sh` reruns preceding R30-C-A/R30-C/R30-B/R30-A chain,
exact native image rebuilds and all tests. **1,161,842 new checks/groups**:
all 1,114,112 code-point property lookups (surrogate refusal), all 1,187
official segmentation vectors, 18,000 property-balanced sequences,
12,276 official-boundary editing actions, 15,000 random grapheme editing
actions, boundary/error cases, 1,197 native CLI cases, 14 exact old app
rebuilds and 21 actual Xorg groups. Independent lookback oracle, canaries,
exact byte/scalar pairs, full pixel comparisons and cross-client clipboard
checks. Counts are case/group counts, not coverage percentages.

The bounded 15.1 default grapheme subgate now passes; no claim of newer Unicode
versions or tailored segmentation. Still missing native complex-script
shaping (including Bengali), bidi ordering, variable metrics, IME,
broader font coverage, visual cluster layout and wider clipboard/input
interoperability. XWayland/native Wayland also open. Full expanded SDK
remains 1/14 gates (7.1% by count) with no physical or production certification.
