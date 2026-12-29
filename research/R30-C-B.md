# R30-C-B — Unicode 15.1 grapheme-aware text editing

R30-C-B extends the candidate from 38 to 42 catalog entries without
modifying any of the prior 38 descriptors or payloads. Three directly
authored RX routines (8,030 bytes including embedded frozen routines) and
a 15,656-byte immutable Unicode property table implement default extended
grapheme boundaries and transactional grapheme-aware editing. The
Unicode 15.1 data and vectors are licensed and source-pinned.

All 1,187 official Unicode 15.1 boundary vectors pass, alongside 1,114,112
property cases, 18,000 randomized property-balanced sequences, 12,276
official vector editing actions, 15,000 random editing actions, native
CLI and refusal checks, 14 exact previous executable rebuilds and 21
actual Xorg groups: **1,161,842 new checks/groups** in total.
The 19,752-byte offsets CLI and 117,368-byte editor use the native SDK
and frozen Core inspector. Actual keyboard/clipboard qualification
demonstrates whole-cluster selection, left/right, backspace, deletion,
copy/cut/paste for combining marks, Bengali conjuncts, emoji ZWJ and flag
sequences. Separate native pixel oracle verifies the current fixed-cell
display; unsupported code points still use replacement glyphs.

Evidence: [ABI, data and reproducibility](../r30cb/README.md),
[component checks](../r30cb/components.json), [Xorg checks](../r30cb/gui.json),
[actual screenshot](../r30cb/preview.png). Full prior verification chain
rerun. Grapheme correctness is not script shaping. Native Bengali shaping,
bidi, variable metrics, visual cluster layout, IME and remaining desktop
compatibility are still open, so expanded full gates remain 1/14.
No physical witness or production promotion.
