# R30-C-X — Native base-first marks and mirrored glyph decisions

Three new literal x86-64 components IDs 201–203, 109 genuine
catalog entries (20 frozen + 78 additional RX + 11 R), all
prior 106 byte-preserved. 201 returns Unicode General_Category
mark/base flags and L4 candidate or explicit font-mirror-required
flag. 202 consumes native L1/L2 output and supplies bounded
same-line/equal odd-level base-first mark reorder, preserving
source scalar, line, level and inverse map. 203 strict UTF-8
single-line consumer. Native SDK-linked executable 57,056 bytes.

All **2,224,128 valid scalar even/odd decisions** and 70,231
mirrored scalar/level combinations pass independent UnicodeData
and BidiMirroring oracle. Unicode 15.1: 553 mirrored scalars,
428 mapped candidates, 125 require font-specific mirrored glyph.
All 861,948 official L2 inputs (91,707 CharacterTest scalar
and UTF-8, 770,241 BidiTest modes) pass independently derived
display policy; these are not official L3/L4 conformance tests.
4,900 mark contexts, 2,400 multiline random cases, 14 hand
vectors, 39 invalid cases, two queries, two maximum/alias cases
and 97 native CLI tests pass. Initial stress failure traced to
a stale reverse-group boundary after group flush; explicit
inactive-group guard added and five focused regressions pass.
Deterministic build and previous full regression chain pass.

[ABI and data provenance](../r30cx/README.md) ·
[Machine-readable results](../r30cx/components.json) ·
[Verification](../r30cx/verify.sh).

No glyphs rendered by this stage. Actual font-specific mirror
glyphs, combining mark attachment/positioning, contextual RTL
shaping, full P1, visual editing, IME, Wayland and accessibility
remain open. Expanded SDK remains 1/14; no frozen release or
production promotion. Next: native directional shaping and
actual glyph/mark geometry.
