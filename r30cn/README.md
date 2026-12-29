# R30-C-N — Unicode 15.1 default numeric line-breaking policy

Bounded native default-policy line-break and authenticated Xorg subgate.
The previous 72 catalog entries remain byte-identical; 74 actual entries
(20 frozen, 48 additional RX, six read-only data assets). The two
policies coexist as distinct version-one component IDs rather than an
implicit change to an existing ABI.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 167 | default_line_opportunities(text,bytes,asset,asset_bytes,map,capacity) -> i64 | 4,296 |
| 168 | default_word_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 16,956 |

Catalog 965,208 bytes, SHA-256
`61c71d946f459baeaade5bfb701f38c9d2083c77ddff68824b3cf8ed6ea60839`.
Both new native IDs use pinned asset 161 and property lookup 162.
No compiler, assembler, external Unicode engine or Python in runtime.
Python is external literal layout/relocation and test tooling; expanded
native SDK selects and links the components; unchanged Core inspects
the actual ELF. The frozen selector refuses the genuine expanded catalog.

## Policy

Pinned reference: [UAX #14, revision 51, Unicode 15.1](https://www.unicode.org/reports/tr14/tr14-51.html),
sections 6.2 and 8.2 Example 7. Restore unconditional LB13 for the
five punctuation classes and replace the Example 7 numeric context
rules with the fourteen default LB25 ordered pairs. Other effective
record, mandatory break, combining inheritance, quote, Hangul, Indic,
RI and emoji logic is unchanged from 165. Native branch predicates
implement pair membership; an independent external oracle uses an
explicit set of ordered class pairs. For example the default suppresses
a break between a closing parenthesis and a currency sign without
requiring a preceding number; the tailored variant permits it.
Five literal policy discriminators exercise both directions of change.
No locale/dictionary segmentation is inferred.

ABI, map values, strict UTF-8, trusted pinned asset and error/atomic
span contract are identical to [R30-C-M](../r30cm/README.md). The
1,024-byte text limit and 0xb000-byte scratch frame remain. Default
word action 168 preserves the 2,080-byte state and 72-byte descriptor,
using 167 before the existing wrap and commit. Both old and new policies
are independently selectable at link time. `default-line-map` is
37,848 bytes; `default-line-editor` is 811,896 bytes, uses authorized
FD3 and 16-byte cookie, and has a distinct native window title.

## Verification

The official LineBreakTest corpus is explicitly tailored, not a
normative default-policy test suite. Reusing all 10,274 input sequences
for differential qualification, 167 matches the independent default
oracle on all cases; 165 separately retains every official expected
map. Exactly 34 corpus maps differ by one boundary each. The linked
standalone default executable independently matches all 10,274
default-oracle maps. This is not a claim that the default policy
passes all official tailored expected outputs.

8,109 exhaustive numeric sequences (2,020 different from tailoring),
five hand-derived discriminators, 8,836 class-context, 13,467
distinct-property-context, 1,770 Indic/dotted context, 24 targeted,
6,000 mixed and 2,000 random policy differential cases. All 1,112,064
valid scalars independently match property lookup and produce native
maps; all 2,048 encoded surrogates atomically refused. Six capacity,
seven malformed/size, eight pointer/extent/capacity refusal cases,
153 further CLI successes and four CLI refusals.

16,000 staged edit transactions (15,658 commits / 342 atomic refusals),
18 specific, 15 descriptor, one bad asset header, one danda case,
seven contextual shape cases and six Indic shape refusals; all 33
earlier executable rebuilds exact under the expanded catalog. 20
actual authenticated Xorg interaction groups with independent HarfBuzz
pixel oracle. GUI uses bounded Bengali repertoire; policy differences
are qualified by native callable and standalone CLI, not an unclaimed
punctuation/shaping GUI demonstration.

Run `sh r30cn/verify.sh` for dependency chain, hash checks, fresh
byte-identical rebuilds and evidence replay.

[Component results](components.json) · [Transaction results](transactions.json)
· [GUI results](gui.json) · [Actual Xorg screenshot](preview.png).

Full expanded SDK gates remain 1/14. General OpenType shaping/bidi,
IME, Wayland, accessibility, physical owner and production acceptance
remain open. Next R30-C-O: extend native shaping repertoire and
qualify mixed punctuation, script and glyph-cluster handling.
