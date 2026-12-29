# R30-C-K — expanded Unicode 15.1 line opportunities and live punctuation

**Bounded native line-breaking and authenticated Xorg subgate PASS.**
66 genuine catalog entries: 20 frozen, 41 additional RX, five R assets.
All 64 previous descriptors and payloads remain identical. The new
2 components use literal x86-64 instructions and existing pinned data.
No compiler, assembler, Python, shaping library or Xlib in the runtime.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 159 | expanded_line_opportunities(text,bytes,asset,asset_bytes,map,capacity) -> i64 | 1,907 |
| 160 | expanded_word_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 14,567 |

Catalog 871,462 bytes, SHA-256
`59cd967f3e4cff042d9cbcbe0bd8cc1153f2e8ee07b5ef35ad92345b51a31a36`.
This genuine 66-entry catalog exceeds the frozen SDK's 64-entry limit;
frozen native selector correctly refuses it, R30-C-I selector builds it.

## Raw class admission and algorithm

159 retains 156's ABI, unchanged immutable PZLB151 property data (154),
and existing strict scalar/property routines. The same exact UTF-8
byte-indexed break map uses 0 forbidden/interior, 1 optional, 2 mandatory.
It supports up to 1,024 bytes, null-output size query, exact atomic
refusal (-22 malformed admission, -95 unsupported raw class, -28 short
capacity). Stable mapped spans and pinned assets are required.

Raw class profile (34 of the 48 property classes):

- Existing AL, HL, NU, ID, CM, ZWJ, SP, ZW, WJ, GL, BK, CR, LF, NL, RI, EB, EM.
- Added AI, XX (LB1 resolve AL), CJ (LB1 resolve NS), B2, BA, BB, CB,
  CL, EX, HY, IN, NS, H2, H3, JL, JV, JT.

Native logic adds applicable LB12a exceptions, LB13 closing/exclamation,
LB16/LB17 contextual space runs, LB20 contingent break, LB21/LB21a
hyphen/punctuation/Hebrew context, LB22 inseparable, the HY×NU portion
of LB25 and LB26 Hangul sequences. Combining inheritance, preceding
effective class, preceding non-space class, RI parity, emoji and
hard-break behavior preserve the previously qualified subset.
This is rule-driven, not a lookup of test strings.

Excluded AK/AP/AS/VF/VI (Indic special rules), CP/OP/QU, IS/SY/PO/PR,
SA and SG. The SG surrogate class is intrinsically invalid UTF-8; the
other 13 classes are explicitly unsupported. Full punctuation/numeric,
dictionary/language tailoring, and full UAX #14 are not claimed.

160 retains 158's 72-byte descriptor and transactional document/clipboard
ABI. It replaces only the line opportunity stage with 159; native
grapheme edit, paragraph shaping and preferred wrap are unchanged.
Bengali danda is now admitted and integrated into actual word wrap.
The strict pinned LTR Bengali shaping repertoire still applies; line
class support for Hangul and other scripts does not imply glyph rendering.

Actual linked `fixtures/line-map` (32,568 bytes): raw UTF-8 stdin,
byte map stdout, status 0 success / 2 invalid or unsupported / 3 I/O /
1 usage. No newline appended; no partial map emitted on invalid input.
Actual `fixtures/line-editor` (806,616 bytes) uses the prior authorized
FD3/cookie Xorg contract with native expanded opportunities on each
redraw and atomic transaction. Both inspected by unchanged native Core.

## Evidence and replay

`sh r30ck/verify.sh` checks sources, replays the previous chain, rebuilds
native fixtures and reruns component, transaction and actual Xorg tests.
4,727 applicable official Unicode 15.1 vectors pass (previously 1,192);
5,547 other vectors explicitly refused. 4,624 class-pair/context cases,
6,000 seeded mixed-context cases, 2,000 exact legacy random cases,
5 capacity cases, 13 excluded class refusals, 7 malformed/oversize
and 8 pointer/extent/capacity refusals. 153 actual standalone CLI success
and 15 refusal cases. Independent external reference derives rule-order
behavior; external Python is only packing/tests.

16,000 transaction differential cases (15,658 commits/342 atomic
refusals), 18 specific transaction cases, 15 descriptor refusals, one
bad asset header refusal and one new danda admission; 27 exact earlier
executable rebuilds. 20 actual authenticated Xorg interaction groups with
independent HarfBuzz pixel oracle, including live Bengali danda
paste, punctuation-aware wrapping and exact clipboard, plus prior
word-aware editing/scroll/lifecycle. [Component evidence](components.json)
· [Transactions](transactions.json) · [Actual GUI tests](gui.json)
· [Actual Xorg capture](preview.png).

Full expanded SDK gates remain 1/14. Full Unicode line breaking, general
OpenType shaping/bidi, IME, Wayland, accessibility and production/physical
certification remain open.
