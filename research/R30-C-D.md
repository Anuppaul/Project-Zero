# R30-C-D — Shaped visual clusters and selection

Bounded LTR single-line lab subgate PASS, not full text or production
acceptance. [ABI, fixtures, source, verification](../r30cd/README.md).
50-entry candidate: prior 47 unchanged, three new literal RX routines
(1,128 B). Native geometry computes cumulative rounded cluster advances,
nearest pointer boundary (later tie), normalized highlight and caret x.
Actual native query supports arbitrary two signed x inputs in its qualified
profile. Native offscreen preview uses forward/reverse/collapsed selection.

33 HarfBuzz/Unicode grapheme geometry cases, 1,200 synthetic layouts,
20,400 hit oracles, 15,575 selection oracles, 143 executable cases,
204,800 exact scene pixels, 18 exact earlier executable rebuilds.
[Preview](../r30cd/preview.png) · [Evidence](../r30cd/components.json).

Existing font profile, 32 px/em, LTR single-line only. Full interactive
shaped editing, broader shaping, Bidi, wrapping, fallback and IME open.
Next: actual native Xorg shaped selection and editing integration.
